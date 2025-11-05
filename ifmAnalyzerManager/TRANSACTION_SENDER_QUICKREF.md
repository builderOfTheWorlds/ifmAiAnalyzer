# Transaction Sender - Quick Reference

## 🚀 Quick Start

1. Start the manager:
   ```bash
   python dashboard.py
   ```

2. Select option `10` (Send Transactions)

3. Type `yes` to confirm

4. Watch real-time logs

5. Press `Ctrl+C` to stop (if needed)

## ⚙️ Configuration

Edit: `../ifmAnalyzerTrxSender/.env`

```env
TRX_API_ENDPOINT=http://ifm_proxy:5687
TRX_RATE_LIMIT=0
TRX_BATCH_SIZE=10
TRX_RETRY_ON_FAILURE=false
TRX_MAX_RETRIES=3
```

## 📊 Status Check

**CLI**: Shows as "[Manual]" in service list

**Web**: View at `http://localhost:5691`
- Shows last run time
- Success/failed counts
- Visual status indicators

## 📁 Required Files

- **Excel**: `../ifmAnalyzerTrxSender/data/transactions.xlsx`
- **Template** (optional): `../ifmAnalyzerTrxSender/config/template.json`

## ✅ Prerequisites

- ✓ Proxy service must be running
- ✓ Excel file must exist (or template for auto-generation)

## 🔧 Common Commands

**View logs after run**:
- CLI: Option 5 → Select "Transaction Sender"
- Docker: `docker logs ifm_transaction_sender`

**Check state file**:
```bash
docker exec ifm_dashboard cat /tmp/ifm_transaction_sender_state.json
```

## ⚠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| "Proxy not running" | Start services: Option 1 |
| "Excel file not found" | Create/check file path |
| "Connection refused" | Verify proxy health |
| No web status | Run at least once first |

## 📖 Full Documentation

See: `TRANSACTION_SENDER_INTEGRATION.md`

## 🎯 Key Points

- **Manual only** - Won't auto-start
- **One at a time** - Wait for completion
- **Real-time logs** - Watch progress live
- **Status tracked** - View in web dashboard
- **Safe interruption** - Ctrl+C works properly
