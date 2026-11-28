import subprocess
import time
try:
    import winsound
except ImportError:
    winsound = None
import pandas as pd
import ping3
import psutil
import streamlit as st

st.set_page_config(page_title="Network Guardian", page_icon="🛡️", layout="wide")

st.title("🛡️ مراقب الشبكة الذكي - Network Guardian")
st.markdown("---")

if "history" not in st.session_state:
    st.session_state.history = []

# إعدادات التنبيهات والمراقبة من الشريط الجانبي
st.sidebar.header("⚙️ إعدادات التنبيهات")
max_mb = st.sidebar.number_input(
    "حد التنبيه للبيانات المستقبلة (MB)", min_value=50.0, value=1000.0, step=50.0
)
sound_alert = st.sidebar.checkbox("تفعيل صوت التنبيه عند وجود مشكلة", value=True)
auto_refresh = st.sidebar.checkbox("تحديث تلقائي كل 5 ثوانٍ", value=False)


def play_alert_sound():
    if sound_alert:
        try:
            winsound.MessageBeep(winsound.MB_ICONHAND)
        except Exception:
            pass


def classify_device(ip_addr: str) -> str:
    if ip_addr.endswith(".1"):
        return "الراوتر / البوابة (Gateway)"
    return "جهاز شبكة محلية (Client)"


# 1. فحص حالة الاتصال وقياس استهلاك الشبكة
ping_raw = ping3.ping("8.8.8.8", timeout=2)
ping_ms = round(ping_raw * 1000, 1) if ping_raw else 0.0

net = psutil.net_io_counters()
download_mb = round(net.bytes_recv / (1024**2), 2)
upload_mb = round(net.bytes_sent / (1024**2), 2)
current_time = time.strftime("%H:%M:%S")

st.session_state.history.append(
    {
        "الوقت": current_time,
        "Ping (ms)": ping_ms,
        "Download (MB)": download_mb,
        "Upload (MB)": upload_mb,
    }
)
st.session_state.history = st.session_state.history[-30:]
hist_df = pd.DataFrame(st.session_state.history).set_index("الوقت")

# 2. التنبيهات الفورية
alerts = []
if not ping_raw:
    alerts.append("🔴 انقطاع الاتصال بالإنترنت! تعذر الوصول إلى 8.8.8.8.")
if download_mb > max_mb:
    alerts.append(
        f"🟠 ارتفاع استهلاك البيانات المستقبلة ({download_mb} MB) تجاوز الحد المحدد ({max_mb} MB)."
    )

if alerts:
    for msg in alerts:
        st.error(msg)
    play_alert_sound()

# 3. البطاقات الرئيسية
col1, col2, col3 = st.columns(3)

with col1:
    if ping_raw:
        st.success(f"🟢 الاتصال مستقر ({ping_ms} ms)")
    else:
        st.error("🔴 الاتصال منقطع")

with col2:
    st.metric("📥 البيانات المستقبلة (Download)", f"{download_mb} MB")

with col3:
    st.metric("📤 البيانات المرسلة (Upload)", f"{upload_mb} MB")

st.markdown("---")

# 4. الرسوم البيانية الحية
st.subheader("📈 الرسوم البيانية الحية لأداء الشبكة")
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.caption("زمن الاستجابة Ping (ms) مع الوقت")
    st.line_chart(hist_df[["Ping (ms)"]], width="stretch")

with chart_col2:
    st.caption("البيانات المستقبلة والمرسلة Download / Upload (MB)")
    st.line_chart(hist_df[["Download (MB)", "Upload (MB)"]], width="stretch")

st.markdown("---")
st.subheader("💻 الأجهزة المكتشفة على الشبكة المحلية")

# 5. جلب الأجهزة المتصلة من جدول ARP
try:
    output = subprocess.check_output("arp -a", shell=True).decode("utf-8", errors="ignore")
except Exception as e:
    output = ""
    st.info("ملاحظة: فحص جدول الشبكة المحلية (ARP) غير متاح على خادم السحابة، ويعمل عند تشغيل التطبيق محلياً.")
devices = []
for line in output.splitlines():
    if "dynamic" in line.lower() or "حيوي" in line:
        parts = line.split()
        if len(parts) >= 2:
            ip_val = parts[0]
            mac_val = parts[1]
            devices.append(
                {
                    "عنوان IP": ip_val,
                    "عنوان MAC": mac_val,
                    "نوع الجهاز": classify_device(ip_val),
                    "الحالة": "متصل 🟢",
                }
            )

if devices:
    st.dataframe(pd.DataFrame(devices), width="stretch")
else:
    st.info("جاري فحص الأجهزة... تأكدي من اتصالك بالشبكة.")

btn_col1, btn_col2 = st.columns([1, 5])
with btn_col1:
    if st.button("🔄 تحديث البيانات الآن", key="refresh_btn"):
        st.rerun()
with btn_col2:
    if st.button("🗑️ مسح سجل الرسوم", key="clear_chart_btn"):
        st.session_state.history = []
        st.rerun()

if auto_refresh:
    time.sleep(5)
    st.rerun()
