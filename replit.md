# Tepthon - منصة تنصيب UserBot | مصنع اليوزر بوت الشامل

## Overview
**Tepthon** is a comprehensive system designed for creating and managing UserBots for personal Telegram accounts. It offers a Heroku-style web deployment platform for easy UserBot setup and an advanced factory system capable of managing 108 users with extensive features. The project aims to provide a stable, feature-rich, and user-friendly environment for Telegram UserBots, with a strong focus on Arabic localization and secure data handling.

## User Preferences
- واجهة عربية كاملة 100%
- أزرار تفاعلية للوصول للأوامر
- أمان عالي مع تشفير البيانات الحساسة
- سهولة الإعداد والتشغيل
- دعم جميع أنواع المحادثات (خاص، مجموعة، قناة)
- استقرار وأداء عالي
- تصميم نظيف واحترافي يطابق Heroku

## System Architecture

### UI/UX Decisions
- **Web Deployment Platform:** Heroku-inspired design with purple color scheme, full Arabic interface with RTL support, and a simplified 3-field deployment form. Includes live statistics and a detailed credits page.
- **UserBot Factory:** Full Arabic interface with interactive buttons. Commands are accessed via `.الاوامر` and categorized into numbered lists (`.م1` to `.م38`).
- **StringGen Bot:** Modern, calm design with clear Arabic messages and interactive buttons.

### Technical Implementations
- **Web Deployment Platform (`deploy_app.py`):** Flask web server, PostgreSQL for bot data, Fernet encryption for sensitive information, subprocess for running each bot, and a statistics system.
- **UserBot Factory (`main.py`):** Built with Python 3.8+ using the Telethon library, manages sessions via `StringSession`, and features a modular design where each feature resides in a separate file.
- **StringGen Bot (`stringgen_bot/stringgen.py`):** Professional bot for extracting Session Strings with robust security features including mandatory channel subscriptions, advanced rate limiting (3 sessions/day, 5-minute wait), a blacklist, and detailed logging. Uses SQLite for data storage.
- **Performance Optimization:** Full migration from JSON to PostgreSQL for 40-50x faster operations, smart in-memory caching with TTL and LRU eviction, parallel feature loading using `ThreadPoolExecutor`, and optimized queries. This results in a 2-5x overall speed improvement.
- **Time Commands Auto-Restart System:** Persistent storage of time commands (`.اسم وقتي`, `.بايو وقتي`) using PostgreSQL allows them to automatically resume after bot restarts without user reconfiguration.

### Feature Specifications
- **Core & Management:** Basic commands like `.ping`, `.معلومات`, `.ايدي`, `.الاوامر`, and administrative actions such as kick, ban, mute, delete, and admin promotion with direct permission application.
- **Automated Actions:** Time-based profile updates (`.الاسم_تلقائي`, `.البايو_تلقائي`, `.البروفايل_تلقائي`) supporting 15 timezones and 27 number decoration styles.
- **Messaging & Communication:** Broadcasts, private message protection with automatic warning deletion, real WhatsApp integration, advanced tagging, and self-destructing message saving.
- **Content & Media:** Media conversion, text-to-voice, Telegram story and Instagram video downloads, automatic text formatting, and Arabic translation using `deep-translator`.
- **Utility & Advanced:** AI interactions, impersonation, mandatory subscription enforcement, virtual banking, fake status actions, and a temporary email system.
- **User Monitoring (م35):** Real-time monitoring of user profile changes (name, username, bio, profile picture) with instant notifications.
- **Entertainment & Fun (م36):** Over 16 entertainment commands including animated police, circles, deployment messages, and marriage/divorce with GIF support.
- **Assignment Commands (م37):** Templates for customizing check, protection, and ID messages, as well as welcome photos and videos.
- **Contact Bot (م38):** Personal contact bot setup with customizable welcome messages and predefined reason buttons.
- **Control Panel & Assistants:** Factory control panel for main owners, assistant management, and a factory lock/unlock system.

### System Design Choices
The project emphasizes a unified, modular, and streamlined operational environment. Data persistence is handled via PostgreSQL with Connection Pool, smart caching, and robust error handling. The design prioritizes modularity through categorized commands. A comprehensive health monitoring and auto-restart system ensures continuous stability.

## External Dependencies
- **Telethon:** Python library for Telegram API interaction.
- **Flask:** Web framework for the deployment platform.
- **PostgreSQL:** Cloud database for data persistence with Connection Pool and smart caching.
- **psycopg2-binary:** PostgreSQL adapter for Python.
- **Fernet (cryptography):** Secure data encryption.
- **psutil:** System usage information.
- **OpenAI GPT-3.5:** Artificial intelligence features.
- **Whapi.Cloud, WhatsApp Cloud API, WAHA:** Real WhatsApp integration.
- **ffmpeg, PIL, pydub, gtts, yt-dlp:** Media conversion, text-to-speech, video downloading.
- **deep-translator:** Text translation to Arabic.
- **1SecMail API:** Temporary email system.