# VLSM Subnet Planner — مخطط تقسيم الشبكات VLSM

مشروع تعليمي صغير بمساعدة الذكاء الاصطناعي: يخطط تقسيم شبكة IPv4 واحدة إلى
شبكات فرعية بأحجام مختلفة (VLSM) حسب عدد الأجهزة المطلوب لكل قطاع، مثل
المكاتب وكاميرات CCTV وWi-Fi الضيوف والطابعات، ويقترح أول عنوان كبوابة
افتراضية. يعمل دون اتصال ولا يرسل أي حركة على الشبكة.

An offline educational IPv4 VLSM planner. Give it a base network and named
host requirements; it allocates the smallest sufficient subnet for each
segment, largest first, and reports network, usable range, broadcast,
suggested gateway, and spare capacity.

## الاستخدام / Usage

```bash
python3 vlsm_planner.py 192.168.10.0/24 examples/segments.csv
python3 vlsm_planner.py 192.168.10.0/24 examples/segments.csv --json
```

ملف CSV يحتاج عمودين: `name,hosts` — انظر `examples/segments.csv`.

## مثال على المخرجات / Example output

```text
Segment            Network            Usable range                       Gateway          Spare
------------------------------------------------------------------------------------------------
Office             192.168.10.0/25    192.168.10.1 - 192.168.10.126     192.168.10.1     36
CCTV               192.168.10.128/26  192.168.10.129 - 192.168.10.190   192.168.10.129   22
Guest-WiFi         192.168.10.192/27  192.168.10.193 - 192.168.10.222   192.168.10.193   5
Printers           192.168.10.224/28  192.168.10.225 - 192.168.10.238   192.168.10.225   2
```

## قواعد التصميم / Design notes

- تُرتَّب المتطلبات من الأكبر إلى الأصغر حتى تبقى الكتل محاذاة ولا تتجزأ المساحة.
- يُحجز عنوانا الشبكة والبث، فأصغر شبكة هنا /30 (عنوانان صالحان).
- إذا لم تكفِ الشبكة الأساسية يفشل البرنامج برسالة واضحة بدل إخراج خطة خاطئة.

## الاختبارات / Tests

```bash
python3 -m unittest discover -s tests -v
```

8 اختبارات تغطي أحجام البادئات، الترتيب وعدم التداخل، نطاق العناوين
والبوابة والفائض، التطابق التام، ورفض المدخلات غير الصالحة.

## حدود المشروع / Limits

أداة تخطيط تعليمية ببيانات تجريبية: لا تتصل بأي جهاز، ولا تتحقق من
إعدادات DHCP أو VLAN فعلياً، والبوابة المقترحة مجرد اتفاق شائع (أول عنوان صالح).
