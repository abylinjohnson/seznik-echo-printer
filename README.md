# 🖨️ Thermal Printer Toolkit

A simple Python project to print:

* Daily Bible verses
* To-do lists
* Weather reports
* Images

---

## 📦 Setup (Important)

### 1. Create Virtual Environment

```bash
python -m venv venv
```

### 2. Activate Environment

**Windows:**

```bash
venv\Scripts\activate
```

**Mac/Linux:**

```bash
source venv/bin/activate
```

---

### 3. Install Requirements

```bash
pip install -r requirements.txt
```

---

## 🔑 Environment Variables

Create a `.env` file:

```env
PRINTER_ADDRESS=YOUR_BLUETOOTH_ADDRESS
WRITE_UUID=YOUR_WRITE_UUID
```

---

## 🚀 Run Scripts

### Print Image

```bash
python main.py
```

### Print Bible Verse

```bash
python bible_verse.py
```

### Print To-Do List

```bash
python todo_print.py
```

### Print Weather

```bash
python weather.py
```

---

## ⚠️ Notes

* Printer width: **384px**
* Make sure Bluetooth is ON
* Works with BLE thermal printers

---

Done 👍
