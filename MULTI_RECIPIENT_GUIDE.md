# 👥 Multi-Recipient Feature Guide

Send your backups to multiple people at once - perfect for sharing with friends and family!

## 🚀 Quick Setup

### 1. Configure Your Bot Token (One Time)

1. Open Save Manager
2. Click **⚙️ Settings**
3. Go to **Telegram** tab
4. Paste your **Bot Token** from @BotFather
5. Click **💾 Save Bot Token**

### 2. Add Recipients

In the same Settings → Telegram tab:

1. Click **+ Add Chat**
2. Enter a **Display Name** (e.g., "John", "Mom", "Gaming Group")
3. Enter their **Chat ID**
   - They get this from [@userinfobot](https://t.me/userinfobot)
   - Positive number = person (e.g., `123456789`)
   - Negative number = group (e.g., `-987654321`)
4. Click **Save**

### 3. Enable/Disable Recipients

- ✅ **Checked** = Will receive backups
- ☐ **Unchecked** = Won't receive backups

You can toggle this anytime without removing them!

## 📤 How It Works

When you click **🚀 Backup Now**:

1. Backup is created
2. Sent to **all enabled recipients**
3. Each person gets the backup in their Telegram chat
4. Status bar shows: "🟢 Telegram: 3 recipients enabled"

## 💡 Use Cases

### Share Game Saves with Friends
```
✅ John (123456789)
✅ Sarah (234567890)
☐ Gaming Group (-987654321)  [Temporarily disabled]
```

### Family Backup Sharing
```
✅ Mom (111222333)
✅ Dad (444555666)
✅ Home Server Bot (777888999)
```

### Backup to Multiple Locations
```
✅ Personal Chat (your_id)
✅ Private Channel (-1001234567890)
✅ Backup Bot (bot_id)
```

## 🛠️ Managing Recipients

### Edit a Recipient
1. Click **✏️** next to the recipient
2. Change name or chat ID
3. Click **Save**

### Remove a Recipient
1. Click **🗑️** next to the recipient
2. Confirm deletion
3. They won't receive future backups

### Temporarily Disable
- Just **uncheck** the checkbox
- No need to remove them!

## ⚠️ Important Notes

### Chat IDs Must Be Correct
- **Wrong ID** = Backup fails for that person
- **Test first**: Send a small test backup

### Bot Must Be Started
Each recipient must:
1. Search for your bot on Telegram
2. Click **Start**
3. Otherwise bot can't send them files

### Groups & Channels
For groups/channels:
1. Add your bot as admin
2. Bot needs "Send Messages" permission
3. Use negative chat ID (starts with `-`)

## 🎯 Pro Tips

### Tip 1: Use Descriptive Names
```
✅ John - Gaming PC
✅ Sarah - Laptop  
✅ Home Server
```

### Tip 2: Create Backups Groups
Create a Telegram group:
1. Add friends to group
2. Add your bot to group
3. Use group's chat ID
4. Everyone gets backups!

### Tip 3: Test Connection
Send a small backup first to verify:
- Bot token is correct
- Chat IDs are correct
- Recipients clicked "Start"

## 🆘 Troubleshooting

### "Failed to upload to [Name]"
- ✅ Check chat ID is correct
- ✅ Make sure they started the bot
- ✅ For groups: bot is admin with send permissions

### "No recipients configured"
- ✅ Add at least one recipient
- ✅ Enable at least one recipient (checkbox)

### Recipient Not Receiving
1. They must **start a chat** with your bot first
2. Send `/start` to the bot
3. Then try backup again

## 🔄 Migration from Old Version

If you had a single chat ID before:
- ✅ **Auto-migrated** to "Me" recipient
- ✅ Everything works the same
- ✅ Just add more recipients now!

---

**Need help?** Check the main [README.md](README.md) or open an issue on GitHub!
