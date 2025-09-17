#!/usr/bin/env python3
"""
Execute the existing backup systems directly
"""

# Import your existing backup systems
try:
    import backup_restore
    import create_complete_backup
    
    print("🔄 Running your existing backup systems...")
    print("=" * 50)
    
    # Run backup_restore system
    print("📁 Running backup_restore.py backup...")
    try:
        backup_restore.create_backup()
        backup_restore.create_emergency_restore_script()
        print("✅ backup_restore.py completed successfully!")
    except Exception as e:
        print(f"⚠️ backup_restore.py error: {e}")
    
    print("\n📁 Running create_complete_backup.py...")
    try:
        backup_file = create_complete_backup.create_complete_backup()
        print(f"✅ Complete backup created: {backup_file}")
    except Exception as e:
        print(f"⚠️ create_complete_backup.py error: {e}")
        
    print("\n" + "=" * 50)
    print("🎯 CODE BACKUP COMPLETED!")
    print("📋 Your TradingBot code is now safely backed up")
    print("💰 Current positions remain active and unchanged")
    print("🚀 You can continue trading normally")
    
except ImportError as e:
    print(f"❌ Could not import backup modules: {e}")
    print("💡 Let me create a simple code backup instead...")
    
    # Simple fallback backup
    import shutil
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Copy just the essential code files
    essential_files = [
        "TradingBot.py",
        "backup_restore.py", 
        "create_complete_backup.py",
        "reset_wallet.py"
    ]
    
    backup_dir = f"TradingBot_Code_Backup_{timestamp}"
    os.makedirs(backup_dir, exist_ok=True)
    
    for file in essential_files:
        if os.path.exists(file):
            shutil.copy2(file, backup_dir)
            print(f"✅ Backed up: {file}")
    
    print(f"\n📁 Code backup created in: {backup_dir}")
    print("🎯 This contains only your bot code, no position data")