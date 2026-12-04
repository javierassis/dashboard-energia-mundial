# ⚡ ¿Cómo se produce la electricidad en el mundo? — Dashboard interactivo

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://dashboard-energia-mundial-franciscozapa.streamlit.app/)

**Dashboard publicado:** https://dashboard-energia-mundial-franciscozapa.streamlit.app/

## Descripción del proyecto

Este proyecto presenta, en un tablero interactivo construido con Streamlit, los resultados del análisis exploratorio de datos (EDA) que desarrollé en la Tarea 3 del curso *Programación para el análisis de datos*. El tablero no es un análisis nuevo: usa los mismos datos, la misma clasificación de fuentes y la misma prueba estadística, pero los presenta en un lenguaje pensado para directivos y profesionales que no son especialistas en datos.

Los datos provienen de la **Global Power Plant Database v1.3.0** del World Resources Institute (WRI), una base abierta con **34 936 plantas de generación eléctrica de 167 países**. Para cada planta registra su capacidad instalada (MW), su combustible principal, su ubicación, su año de entrada en operación y, cuando existe, la energía que produjo.

Elegí este dataset porque combina variables numéricas, categóricas, temporales y geográficas, y porque permite responder una pregunta relevante para la transición energética: *¿cómo se distribuye la capacidad de generación según la fuente y el tamaño de las plantas, y son distintas las plantas fósiles de las renovables?* Además, sus problemas de completitud (años y producción faltantes) son un caso real de calidad de datos, un tema cercano a mi trabajo como ingeniero de sistemas.

## Captura del dashboard

![Dashboard funcionando](captura_dashboard.png)

## Hallazgos principales del EDA

- **Muchas plantas no significa mucha capacidad.** Entre plantas fósiles y renovables, 3 de cada 4 son renovables, pero las fósiles concentran el 65 % de la capacidad mundial instalada.
- **Las plantas fósiles son casi 7 veces más grandes.** Una planta fósil promedio tiene unos 430 MW y una renovable unos 63 MW. La prueba t de Welch confirma que la diferencia no se debe al azar (t ≈ 48, p < 0,001).
- **Las plantas nuevas son cada vez más pequeñas.** Desde 2010 entran en operación muchas más plantas por año, pero de menor tamaño, en su mayoría solares y eólicas.
- **Más grande, más energía, pero con matices.** La capacidad y la energía realmente producida en 2019 se mueven juntas (correlación de 0,85); la correlación de 0,95 con la generación *estimada* es artificial, porque el WRI la calcula a partir de la capacidad.
- **Datos incompletos.** La mitad de las plantas no tiene año de operación y solo una de cada cuatro reporta producción real, lo que limita las conclusiones.

## Estructura del repositorio

| Archivo | Contenido |
|---|---|
| `app.py` | Código del dashboard (comentado por secciones) |
| `global_power_plant_database.csv` | Dataset original del WRI (≈ 12 MB) |
| `narrativa.md` | Texto de la sección de hallazgos para audiencia no técnica |
| `requirements.txt` | Librerías necesarias |
| `.streamlit/config.toml` | Tema visual de la aplicación |
| `captura_dashboard.png` | Captura del dashboard publicado |

## Instalación y ejecución local

Requisitos: Python 3.10 o superior y Git.

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/javierassis/dashboard-energia-mundial.git
   cd dashboard-energia-mundial
   ```
2. (Opcional) Crear y activar un entorno virtual:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```
3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar la aplicación:
   ```bash
   streamlit run app.py
   ```
5. Abrir en el navegador `http://localhost:8501`.

## Fuente de datos

Global Energy Observatory, Google, KTH Royal Institute of Technology in Stockholm, Enipedia, & World Resources Institute. (2021). *Global Power Plant Database* (Versión 1.3.0) [Conjunto de datos]. https://datasets.wri.org/dataset/globalpowerplantdatabase

## Autor

**Francisco Javier Zapa Doria** · Grupo 203008069_1
Curso *Programación para el análisis de datos* (203008069) · Especialización en Ciencia de Datos y Analítica · ECBTI – Universidad Nacional Abierta y a Distancia (UNAD) · Diciembre de 2026
