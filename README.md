# ☁️ Save Manager

A modern desktop application for backing up your files to Telegram. Perfect for game saves, documents, project files, or any data you want to keep safe in the cloud.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)

## ✨ Features

- **📁 Multi-Directory Tracking** - Monitor multiple folders simultaneously
- **🚀 One-Click Backup** - Compress and upload with a single click
- **📱 Telegram Integration** - Securely store backups in your Telegram chat
- **⏰ Scheduled Backups** - Automatic hourly, daily, or weekly backups
- **📜 Backup History** - Track all your backups with timestamps and sizes
- **🎨 Modern UI** - Clean, dark-mode interface with CustomTkinter
- **🔒 Secure** - Your data stays in your personal Telegram chat
- **📦 Smart Compression** - Configurable compression levels
- **🔄 Large File Support** - Automatic splitting for files over 50MB

## 📸 Screenshots

*Coming soon*

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- A Telegram account

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/HajDragon/Save-Manager.git
   cd Save-Manager
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python main.py
   ```

## 🤖 Telegram Bot Setup

To send backups to Telegram, you'll need to create a bot:

1. **Create a bot**
   - Open Telegram and search for [@BotFather](https://t.me/BotFather)
   - Send `/newbot` and follow the instructions
   - Save the **Bot Token** you receive

2. **Get your Chat ID**
   - Start a chat with your new bot (click Start)
   - Search for [@userinfobot](https://t.me/userinfobot) 
   - Send any message to get your **Chat ID**

3. **Configure in Save Manager**
   - Click ⚙️ Settings
   - Enter your Bot Token and Chat ID
   - Click "Test Connection" to verify
   - Save settings

## 📖 Usage

### Adding Directories

1. Click **"+ Add Directory"**
2. Enter a display name (e.g., "Game Saves")
3. Browse or paste the folder path
4. Optionally configure exclude patterns
5. Click **Save**

### Creating a Backup

1. Enable the directories you want to backup (checkbox)
2. Click **"🚀 Backup Now"**
3. Review the size estimate
4. Confirm to start the backup
5. Wait for upload to complete

### Automatic Backups

1. Go to **Settings → Backup**
2. Enable "Automatic backups"
3. Select interval (hourly/daily/weekly)
4. Set preferred time
5. Save settings

## 🏗️ Project Structure

```
Save-Manager/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
│
├── gui/                   # User interface components
│   ├── __init__.py
│   ├── main_window.py     # Main application window
│   ├── settings_dialog.py # Settings configuration
│   └── directory_manager.py # Directory list management
│
├── core/                  # Core business logic
│   ├── __init__.py
│   ├── backup_manager.py  # Backup orchestration
│   ├── file_processor.py  # File operations & compression
│   └── telegram_client.py # Telegram API integration
│
└── utils/                 # Utilities
    ├── __init__.py
    ├── config_manager.py  # Configuration persistence
    ├── logger.py          # Logging setup
    └── scheduler.py       # Automatic backup scheduling
```

## ⚙️ Configuration

Configuration is stored in `~/SaveManager/config.json`:

```json
{
  "telegram": {
    "bot_token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID"
  },
  "directories": [
    {
      "path": "C:/Users/You/Games/SaveData",
      "name": "Game Saves",
      "enabled": true,
      "exclude_patterns": ["*.tmp", "*.log"]
    }
  ],
  "backup_settings": {
    "compression_level": 6,
    "auto_backup_enabled": false,
    "auto_backup_interval": "daily",
    "auto_backup_time": "02:00"
  }
}
```

## 🛠️ Development

### Setting up for development

```bash
# Clone and enter directory
git clone https://github.com/HajDragon/Save-Manager.git
cd Save-Manager

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Run in development
python main.py
```

### Building an executable

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "SaveManager" --icon=assets/icon.ico main.py
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) for the modern UI framework
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) for Telegram API
- All contributors and users of this project

## 📬 Support

- **Issues**: [GitHub Issues](https://github.com/HajDragon/Save-Manager/issues)
- **Discussions**: [GitHub Discussions](https://github.com/HajDragon/Save-Manager/discussions)

---

Made with ❤️ for gamers and data hoarders everywhere
