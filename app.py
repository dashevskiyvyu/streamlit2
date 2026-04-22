import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import StringIO
import chardet

# Настройка страницы
st.set_page_config(page_title="CSV Analyzer", layout="wide")
st.title("📊 CSV Analyzer — анализ табличных данных")
st.markdown("Загрузите CSV-файл и исследуйте данные в интерактивном режиме")

# Кеширование загрузки данных
@st.cache_data
def load_csv(file):
    # Определение кодировки
    raw_data = file.read()
    result = chardet.detect(raw_data)
    encoding = result['encoding'] if result['encoding'] else 'utf-8'
    
    # Пробуем разные разделители
    for sep in [',', ';', '\t', '|']:
        try:
            df = pd.read_csv(StringIO(raw_data.decode(encoding)), sep=sep)
            if len(df.columns) > 1:
                return df, None
        except:
            continue
    
    # Если не получилось — возвращаем ошибку
    try:
        df = pd.read_csv(StringIO(raw_data.decode(encoding)))
        return df, None
    except Exception as e:
        return None, str(e)

# Кеширование определения типов столбцов
@st.cache_data
def detect_column_types(df):
    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns.tolist()
    text_cols = df.select_dtypes(include=['object']).columns.tolist()
    
    # Попытка конвертировать текстовые столбцы в даты
    datetime_cols = []
    for col in text_cols[:]:
        try:
            pd.to_datetime(df[col], errors='raise')
            datetime_cols.append(col)
            text_cols.remove(col)
        except:
            pass
    
    return numeric_cols, text_cols, datetime_cols

# Кеширование статистики
@st.cache_data
def calculate_stats(df, column):
    data = df[column].dropna()
    if len(data) == 0:
        return None
    
    return {
        'Среднее': data.mean(),
        'Медиана': data.median(),
        'СКО': data.std(),
        'Минимум': data.min(),
        'Максимум': data.max(),
        'Количество': len(data)
    }

# Загрузка файла
uploaded_file = st.file_uploader("Выберите CSV-файл", type=['csv'])

if uploaded_file is not None:
    # Загрузка данных
    with st.spinner("Загружаем и анализируем файл..."):
        df, error = load_csv(uploaded_file)
    
    if error:
        st.error(f"Ошибка загрузки файла: {error}")
        st.stop()
    
    if df is None or df.empty:
        st.error("Не удалось загрузить данные или файл пуст")
        st.stop()
    
    # Сохраняем в session_state
    st.session_state['df'] = df
    
    # Определяем типы столбцов
    numeric_cols, text_cols, datetime_cols = detect_column_types(df)
    
    # Преобразуем даты
    for col in datetime_cols:
        df[col] = pd.to_datetime(df[col])
    
    st.success(f"✅ Файл загружен: {len(df)} строк, {len(df.columns)} столбцов")
    
    # Отображение таблицы
    st.subheader("📋 Содержимое файла")
    st.dataframe(df, use_container_width=True, height=400)
    
    # Информация о столбцах
    with st.expander("ℹ️ Информация о столбцах"):
        col_info = pd.DataFrame({
            'Тип': df.dtypes,
            'Пропусков': df.isna().sum(),
            'Уникальных': df.nunique()
        })
        st.dataframe(col_info, use_container_width=True)
    
    # Сайдбар для выбора
    st.sidebar.header("⚙️ Настройки анализа")
    
    # Выбор столбца для статистики
    st.sidebar.subheader("📊 Статистический анализ")
    
    if numeric_cols:
        stat_column = st.sidebar.selectbox(
            "Выберите числовой столбец",
            numeric_cols,
            key='stat_col'
        )
        
        if stat_column:
            stats = calculate_stats(df, stat_column)
            if stats:
                st.subheader(f"📈 Статистика для столбца «{stat_column}»")
                
                # Отображение статистики
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Среднее", f"{stats['Среднее']:.2f}")
                    st.metric("Медиана", f"{stats['Медиана']:.2f}")
                with col2:
                    st.metric("СКО", f"{stats['СКО']:.2f}")
                    st.metric("Количество", f"{stats['Количество']}")
                with col3:
                    st.metric("Минимум", f"{stats['Минимум']:.2f}")
                    st.metric("Максимум", f"{stats['Максимум']:.2f}")
                
                # Гистограмма распределения
                fig_hist = px.histogram(
                    df, x=stat_column,
                    title=f"Распределение: {stat_column}",
                    marginal="box"
                )
                st.plotly_chart(fig_hist, use_container_width=True)
    else:
        st.sidebar.warning("Нет числовых столбцов для анализа")
    
    # Построение графиков
    st.sidebar.subheader("📈 Визуализация")
    
    # Выбор типа графика
    chart_type = st.sidebar.selectbox(
        "Тип графика",
        ["Линейный", "Точечный", "Столбчатый"]
    )
    
    # Выбор столбцов для осей
    all_cols = df.columns.tolist()
    
    x_axis = st.sidebar.selectbox(
        "Ось X",
        all_cols,
        key='x_axis'
    )
    
    y_axis = st.sidebar.selectbox(
        "Ось Y",
        all_cols,
        index=min(1, len(all_cols)-1),
        key='y_axis'
    )
    
    # Дополнительные параметры
    if chart_type != "Линейный":
        color_by = st.sidebar.selectbox(
            "Цвет по столбцу (опционально)",
            ["Нет"] + text_cols,
            key='color_by'
        )
    else:
        color_by = "Нет"
    
    # Построение графика
    if x_axis and y_axis:
        st.subheader(f"📉 {chart_type} график: {x_axis} vs {y_axis}")
        
        try:
            if chart_type == "Линейный":
                if color_by != "Нет":
                    fig = px.line(df, x=x_axis, y=y_axis, color=color_by,
                                 title=f"{y_axis} от {x_axis}")
                else:
                    fig = px.line(df, x=x_axis, y=y_axis,
                                 title=f"{y_axis} от {x_axis}")
            
            elif chart_type == "Точечный":
                if color_by != "Нет":
                    fig = px.scatter(df, x=x_axis, y=y_axis, color=color_by,
                                    title=f"{y_axis} vs {x_axis}")
                else:
                    fig = px.scatter(df, x=x_axis, y=y_axis,
                                    title=f"{y_axis} vs {x_axis}")
            
            else:  # Столбчатый
                # Агрегируем данные для столбчатого графика
                if df[x_axis].dtype == 'object' or x_axis in datetime_cols:
                    agg_df = df.groupby(x_axis)[y_axis].mean().reset_index()
                    if color_by != "Нет":
                        fig = px.bar(agg_df, x=x_axis, y=y_axis, color=color_by,
                                    title=f"Среднее {y_axis} по {x_axis}")
                    else:
                        fig = px.bar(agg_df, x=x_axis, y=y_axis,
                                    title=f"Среднее {y_axis} по {x_axis}")
                else:
                    st.warning("Для столбчатого графика ось X должна быть категориальной или датой")
                    fig = None
            
            if fig:
                fig.update_layout(
                    xaxis_title=x_axis,
                    yaxis_title=y_axis,
                    hovermode='x unified'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Кнопка скачивания графика
                html_bytes = fig.to_html()
                st.download_button(
                    label="💾 Скачать график (HTML)",
                    data=html_bytes,
                    file_name=f"{chart_type}_{x_axis}_{y_axis}.html",
                    mime="text/html"
                )
        
        except Exception as e:
            st.error(f"Ошибка построения графика: {str(e)}")
    
    # Корреляционная матрица для числовых столбцов
    if len(numeric_cols) > 1:
        st.subheader("🔗 Корреляционная матрица")
        corr_matrix = df[numeric_cols].corr()
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            title="Корреляция числовых признаков",
            color_continuous_scale='RdBu_r'
        )
        st.plotly_chart(fig_corr, use_container_width=True)

else:
    st.info("👆 Загрузите CSV-файл для начала анализа")
    
    # Демо-режим
    st.markdown("---")
    st.markdown("### 🎯 Примеры датасетов для тестирования:")
    st.markdown("""
    - [Iris Dataset](https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv)
    - [Tips Dataset](https://raw.githubusercontent.com/mwaskom/seaborn-data/master/tips.csv)
    - [Titanic Dataset](https://raw.githubusercontent.com/datasciencedojo/datasets/master/titanic.csv)
    """)