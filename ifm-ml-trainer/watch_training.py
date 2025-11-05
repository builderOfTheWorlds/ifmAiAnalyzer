"""
Live Training Monitor
Watches the log file and displays training progress in real-time with color and formatting.
"""
import time
from pathlib import Path
from datetime import datetime
import sys

# ANSI color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'

def colorize(text, color):
    """Add color to text"""
    return f"{color}{text}{Colors.END}"

def monitor_training(log_file="./logs/trainer.log", interval=0.5):
    """
    Monitor training progress from log file in real-time.
    
    Args:
        log_file: Path to log file
        interval: How often to check for new lines (seconds)
    """
    log_path = Path(log_file)
    
    if not log_path.exists():
        print(colorize("❌ Log file not found:", Colors.RED), log_file)
        print(colorize("→ Ensure the service is running", Colors.YELLOW))
        return
    
    print(colorize("="*70, Colors.CYAN))
    print(colorize("🔍 TRAINING MONITOR - Watching logs in real-time", Colors.BOLD))
    print(colorize("="*70, Colors.CYAN))
    print(colorize(f"Log file: {log_path}", Colors.BLUE))
    print(colorize("Press Ctrl+C to stop\n", Colors.YELLOW))
    
    # Track state
    training_active = False
    current_step = 0
    
    # Open file and seek to end
    with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
        # Go to end of file
        f.seek(0, 2)
        
        try:
            while True:
                line = f.readline()
                
                if not line:
                    time.sleep(interval)
                    continue
                
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Detect training start
                if "STARTING MODEL TRAINING" in line:
                    training_active = True
                    current_step = 0
                    print(colorize("\n" + "="*70, Colors.GREEN))
                    print(colorize("🚀 TRAINING STARTED", Colors.GREEN + Colors.BOLD))
                    print(colorize("="*70 + "\n", Colors.GREEN))
                    continue
                
                # Detect training end
                if "TRAINING COMPLETE" in line:
                    print(colorize("\n" + "="*70, Colors.GREEN))
                    print(colorize("✅ TRAINING COMPLETE", Colors.GREEN + Colors.BOLD))
                    print(colorize("="*70 + "\n", Colors.GREEN))
                    training_active = False
                    continue
                
                # During active training, highlight important info
                if training_active or "Step " in line or "Training" in line:
                    
                    # Step indicators
                    if "Step 1/6" in line or "Loading transaction data" in line:
                        current_step = 1
                        print(colorize(f"\n📂 Step 1/6: Loading Data", Colors.CYAN + Colors.BOLD))
                    elif "Step 2/6" in line or "Filtering valid transactions" in line:
                        current_step = 2
                        print(colorize(f"\n🔍 Step 2/6: Filtering Valid Transactions", Colors.CYAN + Colors.BOLD))
                    elif "Step 3/6" in line or "Extracting features" in line:
                        current_step = 3
                        print(colorize(f"\n⚙️  Step 3/6: Extracting Features", Colors.CYAN + Colors.BOLD))
                    elif "Step 4/6" in line or "Splitting data" in line:
                        current_step = 4
                        print(colorize(f"\n📊 Step 4/6: Splitting Data", Colors.CYAN + Colors.BOLD))
                    elif "Step 5/6" in line or line.startswith("Training"):
                        current_step = 5
                        print(colorize(f"\n🧠 Step 5/6: Training Model", Colors.CYAN + Colors.BOLD))
                    elif "Step 6/6" in line or "Evaluating model" in line:
                        current_step = 6
                        print(colorize(f"\n📈 Step 6/6: Evaluating Model", Colors.CYAN + Colors.BOLD))
                    
                    # Transaction counts
                    if "Loaded" in line and "transactions" in line:
                        print(colorize(f"   {line}", Colors.BLUE))
                    elif "Valid transactions:" in line:
                        print(colorize(f"   {line}", Colors.GREEN))
                    elif "Feature matrix:" in line or "Feature extraction complete:" in line:
                        print(colorize(f"   {line}", Colors.GREEN))
                    elif "Train:" in line and "Val:" in line:
                        print(colorize(f"   {line}", Colors.GREEN))
                    
                    # Metrics
                    elif "metrics:" in line.lower() or "MAE=" in line or "R²=" in line:
                        print(colorize(f"   {line}", Colors.GREEN))
                    
                    # Status
                    elif "Status:" in line:
                        if "success" in line.lower():
                            print(colorize(f"   {line}", Colors.GREEN))
                        else:
                            print(colorize(f"   {line}", Colors.RED))
                    elif "Duration:" in line:
                        print(colorize(f"   {line}", Colors.BLUE))
                    elif "Test R²:" in line or "Test MAE:" in line:
                        print(colorize(f"   {line}", Colors.GREEN + Colors.BOLD))
                    
                    # Errors and warnings
                    elif "ERROR" in line:
                        print(colorize(f"   ❌ {line}", Colors.RED + Colors.BOLD))
                    elif "WARNING" in line:
                        print(colorize(f"   ⚠️  {line}", Colors.YELLOW))
                    
                    # Model saving
                    elif "Model saved" in line or "saved to" in line:
                        print(colorize(f"   💾 {line}", Colors.GREEN))
                    
                    # Other important info during training
                    elif current_step > 0:
                        # Only show INFO level and above during training
                        if "INFO" in line or "Training" in line:
                            print(f"   {line}")
        
        except KeyboardInterrupt:
            print(colorize("\n\n👋 Monitoring stopped", Colors.YELLOW))
            sys.exit(0)

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Monitor ML training in real-time")
    parser.add_argument(
        "--log-file",
        default="./logs/trainer.log",
        help="Path to log file (default: ./logs/trainer.log)"
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.5,
        help="Check interval in seconds (default: 0.5)"
    )
    
    args = parser.parse_args()
    
    monitor_training(args.log_file, args.interval)

if __name__ == "__main__":
    main()
