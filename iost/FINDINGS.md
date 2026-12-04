# FINDINGS — IOST L1 (go-iost v4.10.0)

Target: `github.com/iost-official/go-iost` @ **v4.10.0**, HEAD `31ed03d`.
Environment: local clone + local unit tests only. **No IOST infrastructure touched.**
Program: IOST Security & Bug Bounty (https://iost.io/en/security), standard ≤500 USDT,
Critical >1,000 USDT discretionary.

---

## Status: no reportable finding yet. One real code asymmetry recorded (H3) but its
## exploitability needs a block-producer role, which the program's exclusions may cover.

---

## Confirmed observations

### O1 — verifier never applies the pre-activation contract policy (H3) — L2

**Fact (code).** `Isolator.Prepare()` builds a **fresh** `host.Host` every time, so
`restrictContracts` always starts `false`. Two callers set it:

| Path | File:line | Call |
|---|---|---|
| Block **production** | `verifier/executor.go:116` (`baseGen`) | `isolator.SetContractPolicy(!blk.Head.Rules().IsFork4_10_0)` |
| Single-tx execution (RPC `Try`) | `verifier/executor.go:57` | `isolator.SetContractPolicy(!bh.Rules().IsFork4_10_0)` |
| Block **verification** | `verifier/verifier.go:40-53` (`Verify` → `baseVerify` → `verify`) | **no call at all** |

`verify()` (`verifier/verifier.go:87`) does `isolator.ClearTx()` then `PrepareTx`/`Run`/
`PayCost`/`checkReceiptEqual`/`Commit` — it never enables the restriction.

**Fact (runtime, local test).** `vm/host/zz_h3_asymmetry_test.go`:
```
producer: policy=true  err=contract deployment and update temporarily disabled: system.iost/updateCode
verifier: policy=false err=<nil>
```
Same rules object (`IsFork4_10_0=false`), same API call, opposite verdict.

**Interpretation.** Pre-activation, a producer rejects a `setCode`/`updateCode` transaction
(`vm/native/system.go:53,115` → `host.CheckContractChange` → `contractPolicyErr` →
`Isolator.Commit` rolls back → `baseGen` drops the tx). A verifier executing the same tx on
the same rules accepts it.

**Consequence if a non-producer can get such a tx into a block, or if a producer is malicious:**
the produced block is rejected by every honest node → the chain stalls at that height.

**Why this is NOT yet a submittable finding.**
1. The transaction itself is unauthenticated-attacker-controllable, **but** only a block
   producer chooses block contents. Getting a rejected-by-others tx into a block requires
   being the producer for that height (or buying one). The program excludes issues that
   "require compromised administrator, validator, or private keys **unless the report
   demonstrates an additional security-boundary failure**". A producer placing a tx it
   knows will be rejected is inside that exclusion unless a second boundary is crossed.
2. `Verify` is also used for blocks fetched during sync. A hostile producer handing a peer a
   block containing `updateCode` would make the peer **accept** it while the next honest
   producer rejects it — still gated on controlling one producer slot.
3. No local end-to-end block production/verification run has been completed yet
   (`v8vm` needs the proprietary `libv8`/`vmlib` image; `go test ./vm/` fails to build
   without it). So the divergence is proven at the **flag level**, not yet at the
   **block level**.

**Next action to close (either way).** Build a minimal block in a `itest`/`test` harness with
`IsFork4_10_0=false`, include an `updateCode` tx, run `Executor.Gen` then `Verifier.Verify`
on the result, and capture the two divergent outcomes. That is the L3 evidence the report
needs — or the proof that `CheckTxContent`/receipt comparison already blocks it.

### O2 — pre-activation policy is correctly reset per transaction (H1) — REJECTED
`Host.ResetTxState()` clears `contractPolicyErr` but keeps `restrictContracts`
(`vm/host/tx_state.go:22-30`). Test `TestH1_PolicyErrorSurvivesResetTxState` passed:
no leak into the next tx, flag survives. No poisoning primitive.

### O3 — policy gating arithmetic is as documented (H2) — REJECTED
`enabled && !genesisMode && !blockBaseMode` behaves exactly as written for all four
combinations (`TestH2_PolicyGatingArithmetic`, `TestH2b`, `TestH2c` all pass).
Post-activation the restriction never applies; `nil` rules don't panic.

### O4 — block-base path is exempt by design, not by accident
`verifier/executor.go:96` calls `TriggerBlockBaseMode()` **before** `SetContractPolicy` is
ever reached in `baseGen`, and `baseGen` uses `defer isolator.ClearTx()` which resets
`blockBaseMode=false`. Block-base tx actions are `base.iost/exec` only
(`verifier/block_base_tx.go:21`), and `PrepareTx` skips auth entirely in block-base mode —
but the action is not user-supplied, so this is not a primitive.

### O5 — `PayCost` still contains an un-fixed `ilog.Fatalf` (attack surface to probe)
`vm/isolator.go:253`:
```go
if i.t.GasLimit < i.h.GasPaid()*i.t.GasRatio {
    ilog.Fatalf("total gas cost is above limit %v < %v * %v", ...)
}
```
`2b96285` fixed the *other* `Fatalf` in `Run()` (the `vmGasLimit <= 0` branch) by returning an
error instead. The `PayCost` one remains, and `ilog.Fatalf` terminates the node process.
Reaching it requires `GasPaid()` (accumulated cost, `10*Net + CPU`, `core/contract/cost.go:18`)
to exceed `GasLimit/GasRatio` **after** `Run()` — `Run()` already clamps at `vmGasLimit`, and
`Run()` converts overflow into `ErrorRuntime`/"out of gas" without paying. `Tx.CheckGas()`
bounds `GasRatio` to `[100,10000]` and `GasLimit` to `[600000, 400000000]`.
**Status: theorised reachable only if a cost is added outside `Run`'s clamp — not yet
demonstrated. Needs a targeted test that drives `PayCost` with a cost map built by
`PrepareTx` + a large `ToBytes(Full)` payload.**

### O6 — native contracts are protected from unauthorised updates
`vm/native/abi.go:15-22`: if a native ABI set lacks `can_update`, `onlyAdminCanUpdateABI` is
registered, requiring `admin@system` (`RequireAuth(AdminAccount, SystemPermission)`).
`updateNativeCode` also checks `RequireAuth(AdminAccount, SystemPermission)` explicitly
(`vm/native/system.go`). No unauthorised native-code path found.

### O7 — user contract `updateCode` requires the contract's own `can_update`
`Host.UpdateCode` (`vm/host/host.go:246`) returns `ErrUpdateRefused` if the contract has no
`can_update` ABI, and requires the call to return the string `"true"`. Genesis money
contracts all implement it with `requireAuth` **and** throw on failure
(`account.js`, `bonus.js`, `exchange.js`, `ram.js`, `vote_common.js` — verified, the
`return true` after `_requireAuth` is safe because `_requireAuth` throws).
**No auth bypass found in the genesis contracts.**

---

## A / B / C verification round (2026-12-04)

### A — machine-checked proof of O1 (block-level run still blocked)

`/tmp/iost-audit/main.go` walks the real `verifier/` AST and prints every policy call site:

```
CALL SetContractPolicy      in Try            at verifier/executor.go:57:2
CALL TriggerBlockBaseMode   in blockBaseExec  at verifier/executor.go:96:2
CALL SetContractPolicy      in baseGen        at verifier/executor.go:116:2
CALL TriggerBlockBaseMode   in verify         at verifier/verifier.go:95:3

PRODUCER (baseGen) sets policy: YES
VERIFIER Verify        sets policy: NO
VERIFIER baseVerify    sets policy: NO
VERIFIER verify        sets policy: NO
VERIFIER verifyBlockBase sets policy: NO
```

Machine-checked over the shipped source, not a paraphrase. O1 upgraded accordingly.

**Still missing for L3:** an actual `Gen` → `Verify` mismatch on a real block. `verifier`
imports `vm` → `vm/v8vm` (proprietary `libv8`), so no verifier test compiles here. The
remaining route is a fake `vm.Monitor` (it is an interface) so `Isolator` can run without V8.

### B — unauth crash via `DoPay` Fatalf: precondition proven, external trigger NOT found

`vm/host/zz_b_fatal_test.go`, 4 tests passing:

| Test | Result |
|---|---|
| `TestB1_IsContractIsStringOnly` | `IsContract` is a pure string test: `"evil.injected"`→true, `"ContractNotDeployedAtAll"`→true, `"alice"`/`"iost"`→false |
| `TestB2_ContractOwnerLookupPrecondition` | unset `contract_owner` ⇒ `GlobalMapGet` returns `(nil,false)` — precisely the `!ok` that fires `ilog.Fatalf` at `teller.go:138` |
| `TestB3_ContractNameBecomesRAMPayer` | `payRAMInner` falls back to `ctx["contract_name"]`, so the RAM payer is `"ContractFake"` and passes `IsContract` |
| `TestB4_CostMapCanHoldContractPayer` | cost map holds `ContractFake=100` and `alice=50` at once; `DoPay` iterates per payer |

**Why it is not a finding:** both contract writers (`setCode` at `vm/native/system.go:96`,
`initSetCode` at `:180`) `MapPut("contract_owner", actID, …)` in the same action, and no
`MapDel("contract_owner", …)` exists in the tree. A contract-shaped payer therefore always
has an owner. Reaching `!ok` needs a partial commit between `SetCode` and `MapPut`, or an id
created without the `MapPut`. Neither path found.

### C — ContentHash dedup coverage: REJECTED

`core/tx/zz_c_dedup_test.go` mutates every execution-relevant field:

```
Time, Expiration, GasRatio, GasLimit, Delay, ChainID, Reserved, Signers,
ActionContract, ActionName, ActionData, AmountToken, AmountValue
→ all 13 change ContentHash
```
`C2` confirms signatures are excluded from `ContentHash` by design while `Hash()` tracks action
data. No dedup gap, no replay primitive.

### Cleanup

`vm/host/zz_a_policy_static_test.go` and `verifier/zz_a_policy_static_test.go` were deleted —
they could not compile (package imports `v8vm`; duplicate helper). The AST tool replaces them.
Runnable test files: `vm/host/zz_h1_policy_test.go`, `vm/host/zz_h3_asymmetry_test.go`,
`vm/host/zz_b_fatal_test.go`, `core/tx/zz_c_dedup_test.go`.

## Test artifacts added (local only, not committed upstream)

| File | Purpose |
|---|---|
| `vm/host/zz_h1_policy_test.go` | H1 (reset semantics), H2 (gating arithmetic) |
| `vm/host/zz_h3_asymmetry_test.go` | H3 producer/verifier asymmetry |
| `vm/host/zz_b_fatal_test.go` | B1–B4 Fatalf preconditions |
| `core/tx/zz_c_dedup_test.go` | C1–C2 content-hash coverage |
| `/tmp/iost-audit/main.go` | AST proof of policy call sites |

Run: `GOTOOLCHAIN=auto go test ./vm/host/ ./core/tx/ -run 'TestH|TestB|TestC' -v`

## Environment constraints hit

- `go test ./vm/` fails: `vm/v8vm` needs the proprietary V8 binding (`vmlib` / `libv8`),
  only available via `Dockerfile.vmlib`. So whole-isolator execution tests cannot run here.
- `vm/host` and `verifier` compile and test fine.
- No `gcc` on the box (only zig); irrelevant for pure-Go packages.
