# ABIR GLORY BOT — نسخة ME

بوت تصعيد نقاط العشيرة في Free Fire — واجهة ويب كاملة + محرّك MATCH BR + مولّد حسابات ضيف + صيّاد بروكسيات.

## التشغيل محلياً

```bash
pip install -r requirements.txt
python app.py
```

اللوحة تفتح على: `http://localhost:20000`

- `/` بوابة المستخدم
- `/dashboard` لوحة العشيرة
- `/index` الكونسول المباشر
- `/admin-panel` لوحة الإدارة

## النشر على Railway

1. ارفع المجلد على GitHub (بدون مجلد `output` وبدون `.env`).
2. Railway → New Project → Deploy from GitHub repo → اختر الريبو.
3. Railway يقرأ `Procfile` و `requirements.txt` تلقائياً.
4. أضف المتغيرات (Variables) التالية:

| المتغير | القيمة |
|---|---|
| `ADMIN_PASSWORD` | كلمة سر لوحة الأدمن |
| `OWNER_PASSWORD` | كلمة سر المالك |
| `AUTO_JOIN_CLAN_ID` | 3108312985 |
| `FF_RELEASE_VER` | OB56 |
| `FF_GAME_VERSION` | 1.134.21 |
| `GEN_MAX_WORKERS` | 8 |

`PORT` يعطيه Railway تلقائياً — لا تضفه.

## متغيرات اختيارية

| المتغير | الوظيفة |
|---|---|
| `PROXY_URL` | بروكسي واحد بصيغة `http://user:pass@host:port` |
| `PROXY_URLS` | عدة بروكسيات مفصولة بفاصلة |
| `GEN_PROXY_LIST` | مسار/قائمة بروكسيات المولّد |
| `DATA_DIR` | مجلد البيانات (افتراضي `data`) |

## البروكسيات

الملف `data/proxies.txt` فيه البروكسيات الشغالة الجاهزة. لتحديثها:

```bash
python proxy_hunter.py --garena
```

## ملاحظات مهمة

- على Railway القرص مؤقت: أي ملفات تنضاف من اللوحة تروح مع كل إعادة نشر. البروكسيات الثابتة حطها في `data/proxies.txt` أو في متغيرات البيئة.
- العشيرة لازم فيها خانات فاضية + Auto-Accept مفعّل، وإلا الحسابات تنتظر موافقة.
- تسجيل الحسابات الضيف يحتاج IP نظيف (residential / 4G). الـdatacenter يجيب 429 بسرعة.
