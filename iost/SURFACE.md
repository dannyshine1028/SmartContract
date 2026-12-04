# SURFACE — IOST L1 (go-iost v4.10.0)

## Execution architecture (where user input enters the VM)

```
RPC submitTransaction ──> Verifier.Executor.Try()          <- policy SET here
                                 (verifier/executor.go:57)

Block production ────────> Executor.Gen()
   ├─ blockBaseExec()      <- TriggerBlockBaseMode() (executor.go:96)
   │                         block-base tx only (base.iost/exec); auth skipped by design
   └─ baseGen()            <- SetContractPolicy()   (executor.go:116)
        └─ per tx: ClearTx -> PrepareTx -> Run -> PayCost -> Commit

Block validation ────────> Verifier.Verify()               <- policy NEVER set
   ├─ verifyBlockBase()    <- TriggerBlockBaseMode() (verifier.go:95)
   └─ baseVerify() -> verify()  <- ClearTx -> PrepareTx -> Run -> PayCost -> checkReceiptEqual -> Commit
                                   (verifier.go:87-118)
```

## Trust boundaries

| Boundary | Enforced by | Notes |
|---|---|---|
| Tx signature | `Tx.VerifySelf()` → `baseHash()` over `ToBytes(Base)`, publisher over `publishHash()` | verified in `chainbase/block.go` before execution |
| Tx structural validity | `CheckSize`, `CheckGas` (ratio 100–10000, limit 6e5–4e8) | `core/tx/tx.go:294` |
| Action authorization | `Isolator.checkAuth` → `CheckSigners`/`CheckPublisher`/`CheckAmountLimit` | **skipped** in genesis and block-base mode |
| Contract update authorization | `Host.UpdateCode` → contract's own `can_update` must return `"true"` | native contracts get `onlyAdminCanUpdateABI` |
| Native code update | `updateNativeCode` → `RequireAuth(AdminAccount, SystemPermission)` | admin only |
| Pre-activation contract freeze | `CheckContractChange` → `contractPolicyErr` → `Commit` rolls back | **only on Try/Gen, not on Verify** (finding O1) |
| RAM payer attribution | `DBHandler.payRAMInner` → `ctx["contract_name"]` fallback | strings starting with `Contract` or containing `.` are "contracts" |
| Contract owner lookup | `Teller.DoPay` → `GlobalMapGet("system.iost","contract_owner",payer)` | missing owner ⇒ `ilog.Fatalf` (process exit) |

## Reachable crash sinks (`ilog.Fatalf` = os.Exit, not recoverable)

| Location | Trigger condition | External reachability |
|---|---|---|
| `vm/isolator.go:253` | `GasLimit < GasPaid*GasRatio` inside `PayCost` | `Run()` clamps at `vmGasLimit`; needs cost added outside the clamp — not demonstrated |
| `vm/host/teller.go:138` | contract-shaped payer with no `contract_owner` | `setCode`/`initSetCode` always write the owner; no delete path found — not demonstrated |
| `vm/native/gas.go:137` | `newPledge` negative after `pledged.Add(totalDelta)` | unpledge path pre-checks `newPledge.IsNegative()`; same-instant double-unpledge is the only theoretical route |
| `vm/host/gas_manager.go:50` | `common.Decimal.Err != nil` passed to `putFixed` | requires a Decimal carrying an error; not produced by any user path found |
| `consensus/pob/pob.go:61` | witness `NewKeyPair` failure | startup only |
| `consensus/genesis/genesis.go:29,185` | malformed genesis config | local admin only |

## Non-fatal panics (recovered or bounded)

`vm/database/serializer.go:56,112,121` panic on malformed stored values, but
`Marshal` always emits a valid prefix, so a corrupted value cannot be produced through
`Put`/`MapPut`. `vm/host/gas_manager.go:55,102,146,155` panic on storage errors, which
requires DB failure rather than attacker input.

## Assets of value in this VM

- `token.iost` balances (iost, ram, and user tokens) — `vm/native/token_v*.go`
- `system.iost/contract_owner` map — controls who pays RAM for a contract
- contract code + ABI (`setCode`/`updateCode`), gated by `can_update`
- gas pledges — `gas.iost`, `vm/native/gas.go`

## Test-harness constraints

- `go test ./vm/...` (the `vm` package itself) needs `vm/v8vm`, which requires the
  proprietary `libv8` from `Dockerfile.vmlib`. Not available locally.
- `vm/host`, `core/tx`, `verifier` (once v8vm is excluded) compile and run.
- `verifier` package imports `vm` → also needs libv8 for `go test`. Static AST auditing was
  used instead (`/tmp/iost-audit/main.go`).
- Local Go install has a mismatched GOROOT; use
  `GOROOT=/home/user/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.24.13.linux-amd64`.
