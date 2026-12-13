"""Сравнение вариантов обработки запросов маркетплейса."""

import pandas as pd
import streamlit as st

from engine import run


st.set_page_config(page_title="Каналы и фильтры", layout="wide")
st.title("Обработка запросов маркетплейса")
st.caption("Каналы и фильтры · 1 000 с модельного времени · первые 100 с — прогрев")

LABELS = {
    "n": "N₃", "rate": "λ, запросов/с", "seed": "Зерно",
    "throughput": "Успешных/с", "latency": "Заказ, среднее, с", "p95": "Заказ, P95, с",
    "q3": "Очередь F3, среднее", "u3": "Загрузка F3, %",
    "initial": "В системе после прогрева", "arrivals": "Поступило",
    "orders": "Заказы", "stock": "Остатки",
    "cancel": "Отмены", "errors": "Ошибки", "wip": "В системе на конец",
}


@st.cache_data(max_entries=128, show_spinner=False)
def simulate(rate, n, seed):
    return run(rate=rate, n=n, seed=seed)


with st.sidebar:
    st.header("Условия эксперимента")
    rate = st.slider("Поток λ, запросов/с", 0.2, 4.0, 2.0, 0.1)
    n = st.slider("Число обработчиков F3 (N₃)", 1, 6, 2)
    others = st.multiselect("Сравнить с N₃", range(1, 7), default=[1, 3])
    seed = st.number_input("Зерно генератора", 0, 2147483647, 42)
    st.caption("Измените параметры для пересчёта. Все варианты используют одно зерно и одинаковую интенсивность входного потока.")

with st.spinner("Моделирование…"):
    rows = [simulate(rate, k, seed) for k in sorted({n, *others})]
result = next(row for row in rows if row["n"] == n)
st.subheader(f"Выбранный вариант · N₃ = {n}")
a, b, c, d = st.columns(4)
a.metric("Успешных запросов/с", f'{result["throughput"]:.3f}')
b.metric("Среднее время заказа", f'{result["latency"]:.2f} с')
c.metric("Загрузка F3", f'{result["u3"]:.1%}')
d.metric("В системе на конец", int(result["wip"]))

frame = pd.DataFrame(rows, columns=list(LABELS))
frame["u3"] *= 100
if len(rows) > 1:
    st.subheader("Сравнение конфигураций")
    left, right = st.columns(2)
    for panel, key in ((left, "latency"), (right, "q3")):
        panel.markdown(f'**{LABELS[key]}**')
        panel.bar_chart(frame, x="n", y=key, x_label="Число обработчиков F3", y_label=LABELS[key], height=245)
else:
    st.info("Добавьте другое значение N₃ в поле «Сравнить с N₃», чтобы увидеть графики.")

st.subheader("Результаты прогонов")
table = frame.rename(columns=LABELS)
st.dataframe(table.round(3), hide_index=True)
st.caption("Пропускная способность учитывает успешные запросы всех типов. Среднее время и P95 относятся только к успешным заказам. P95 — время, в которое укладываются 95 % таких заказов. Очередь F3 усреднена по времени.")
st.download_button("Скачать результаты (CSV)", table.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), file_name="marketplace.csv", mime="text/csv")
