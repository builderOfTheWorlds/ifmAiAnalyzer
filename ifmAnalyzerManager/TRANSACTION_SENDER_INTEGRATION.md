# Transaction Sender Integration

The Transaction Sender has been integrated into the IFM Analyzer Manager system as a **manual-only service**. This means it won't start automatically with other services but can be triggered on-demand.

## Overview

The Transaction Sender reads transaction data from an Excel file and sends it to the IFM Proxy API. It's designed to generate test transaction data for the IFM Analyzer ecosystem.

## Features

- **Manual Trigger**: Run only when needed via the CLI dashboard
- **Status Tracking**: Last run information displayed in web dashboard
- **Real-time Logs**: Watch transaction progress in real-time
- **Configurable**: All settings managed through `.env` file
- **Automatic Template Generation**: Creates Excel file from JSON template if needed

## Configuration

All configuration is managed through the transaction sender's `.env` file:
`../ifmAnalyzerTrxSender/.env`

### Available Settings

```env
# API Configuration
TRX_API_ENDPOINT=http://ifm_proxy:5687
TRX_API_KEY=

# Rate Limiting
TRX_RATE_LIMIT=0              # Seconds between requests (0 = no limit)
TRX_BATCH_SIZE=10             # Progress update frequency

# Retry Configuration
TRX_RETRY_ON_FAILURE=false    # Retry failed transactions
TRX_MAX_RETRIES=3             # Maximum retry attempts

# File Paths
TRX_EXCEL_FILE=/app/data/transactions.xlsx
TRX_JSON_TEMPLATE=/app/config/template.json

# Logging
TRX_LOG_LEVEL=INFO
```

## Usage

### Via CLI Dashboard

1. Start the CLI dashboard:
   ```bash
   python dashboard.py
   # or
   ./dashboard.sh    # Linux/Mac
   dashboard.bat     # Windows
   ```

2. From the menu, select option **10. Send Transactions (Manual)**

3. Confirm when prompted

4. Watch the real-time logs as transactions are sent

5. Press Ctrl+C if you need to stop early

### Requirements

Before running the transaction sender:
- **Proxy service must be running** - The sender will check and warn if not
- **Excel file must exist** - Located at the configured path, or will be generated from template
- **Valid template** - If Excel file doesn't exist, a JSON template is needed

## How It Works

### Workflow

1. **Validation**: Checks that the Proxy service is running
2. **File Check**: Looks for the Excel file at the configured path
3. **Template Generation** (if needed): Creates Excel file from JSON template
4. **Execution**: Runs the transaction sender with configured parameters
5. **Status Update**: Updates state file with results (success/failed counts)
6. **Cleanup**: Container is automatically removed after completion

### Status Tracking

The transaction sender updates a shared state file that the web dashboard reads:
- **Last Run Time**: When the sender last completed
- **Success Count**: Number of successfully sent transactions
- **Failed Count**: Number of failed transactions
- **Status**: Current state (running, completed, failed, interrupted)

## Web Dashboard Display

The Transaction Sender appears in the web dashboard with:
- **[Manual] indicator**: Shows it's a manual-only service
- **Last Run Information**: 
  - Relative timestamp (e.g., "5m ago", "2h ago")
  - Success/failure counts with visual indicators
  - Color-coded status

### Status Colors
- 🟢 Green border: Last run successful (no failures)
- 🟡 Orange border: Last run had some failures
- 🔴 Red border: Last run failed completely

## Docker Architecture

### Service Definition

The transaction sender is defined in `docker-compose.yml` with:
- **Profile**: `manual` - Requires `--profile manual` to start
- **Restart Policy**: `no` - Won't restart automatically
- **Shared Volume**: State file shared with dashboard for status tracking

### Manual Profile

The manual profile ensures the service:
- Won't start with `docker-compose up`
- Only runs with explicit command: `docker-compose --profile manual up transaction-sender`
- Is automatically removed after completion

## Files and Directories

### Transaction Sender Structure
```
ifmAnalyzerTrxSender/
├── config/              # Configuration files and templates
│   └── template.json    # JSON template for generating Excel
├── data/                # Transaction data files
│   └── transactions.xlsx # Excel file with transactions
├── logs/                # Log files
├── sampleJson/          # Sample JSON files
├── .env                 # Environment configuration
├── generate_template.py # Template generator script
├── send_transactions.py # Main sender script
└── run_with_status.py  # Wrapper with status tracking
```

### Shared Volumes
- **config/**: Read-only access to configuration
- **data/**: Read-write access for Excel files
- **logs/**: Write access for logging
- **state/** (internal): Shared state file with dashboard

## Troubleshooting

### Common Issues

**"Proxy service is not running"**
- Start all services first: Option 1 in CLI dashboard
- Or start just the proxy: `docker-compose up -d proxy`

**"Excel file not found"**
- Check the file exists at `../ifmAnalyzerTrxSender/data/transactions.xlsx`
- Or ensure a valid JSON template exists for auto-generation
- Check the `TRX_EXCEL_FILE` path in `.env`

**"Connection refused" errors**
- Verify the proxy service is healthy
- Check the `TRX_API_ENDPOINT` setting
- Ensure the proxy is accessible from the container network

**No status showing in web dashboard**
- Transaction sender must complete at least one run
- Check the state volume is properly mounted
- Refresh the web dashboard

### Viewing Logs

**During execution**: Logs stream in real-time when running from CLI

**After completion**: 
- CLI: Option 5 → Select "Transaction Sender"
- Docker: `docker logs ifm_transaction_sender`
- Log files: `../ifmAnalyzerTrxSender/logs/`

## Integration Details

### CLI Dashboard Changes
- Added `ServiceConfig` entry with `manual_only=True` flag
- New menu option (10) to trigger the sender
- Proxy health check before execution
- Real-time log streaming during execution

### Web Dashboard Changes
- Transaction sender appears in service list
- **[Manual]** indicator shows it's not auto-started
- Last run section shows:
  - Relative timestamp
  - Success/failed counts
  - Visual status indicators

### Docker Compose Changes
- Service added with `profiles: ["manual"]`
- Shared state volume with dashboard
- Custom command using `run_with_status.py` wrapper
- Environment variables prefixed with `TRX_`

## Best Practices

1. **Test with small batches first**: Start with a small Excel file to verify setup
2. **Monitor resource usage**: Large transaction volumes may impact system performance
3. **Use rate limiting**: Set `TRX_RATE_LIMIT` to avoid overwhelming the target API
4. **Enable retries for production**: Set `TRX_RETRY_ON_FAILURE=true` for reliability
5. **Keep logs**: Check logs after each run to verify success
6. **Regular cleanup**: Old Excel files and logs can be archived or removed

## Future Enhancements

Potential improvements for future versions:
- Schedule automatic runs (cron-like functionality)
- Multiple Excel file support
- Progress bar in web dashboard
- Transaction history and analytics
- Email notifications on completion
- Pause/resume capability
- API endpoint for remote triggering

## Support

For issues or questions:
1. Check the logs (real-time during execution or log files)
2. Verify configuration in `.env` file
3. Ensure all required services are running
4. Review the status in the web dashboard
