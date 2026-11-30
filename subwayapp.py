import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from datetime import date, timedelta

st.set_page_config(
    page_title='서울시 지하철 승하차 인원 분석',
    layout='wide'
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="stSidebar"] {
    background-color: #F1F5F9;
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] p {
    color: #334155;
}

[data-testid="stMetric"] {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 18px;
    text-align: center;
}

[data-testid="stMetricLabel"] {
    justify-content: center;
    color: #475569;
}

[data-testid="stMetricValue"] {
    justify-content: center;
    color: #1E293B;
    font-size: 28px;
    font-weight: 700;
}

[data-testid="stExpander"] {
    border-radius: 10px;
}

[data-baseweb="calendar"] [aria-label*="Saturday"],
[data-baseweb="calendar"] [aria-label="Sa"],
[data-baseweb="calendar"] [aria-label="Sat"],
[role="grid"] [aria-label*="Saturday"],
[role="grid"] [aria-label*="토요일"] {
    color: #2563EB !important;
    font-weight: bold !important;
}

[data-baseweb="calendar"] [aria-label*="Sunday"],
[data-baseweb="calendar"] [aria-label="Su"],
[data-baseweb="calendar"] [aria-label="Sun"],
[role="grid"] [aria-label*="Sunday"],
[role="grid"] [aria-label*="일요일"] {
    color: #DC2626 !important;
    font-weight: bold !important;
}
</style>
""", unsafe_allow_html=True)


API_KEY = st.secrets["seoulkey"]

plt.rcParams['font.family'] = 'NanumGothic'
plt.rcParams['axes.unicode_minus'] = False

st.sidebar.header('조회 조건')
st.sidebar.divider()

selected_date = st.sidebar.date_input(
    '사용일자를 선택하세요.',
    value=date.today() - timedelta(days=7),
    max_value=date.today(),
    format='YYYY/MM/DD'
)

use_date = selected_date.strftime('%Y%m%d')

weekdays = ['월', '화', '수', '목', '금', '토', '일']
weekday = weekdays[selected_date.weekday()]

st.sidebar.markdown(
    '<span style="color:#2563EB;">■ 토요일</span>'
    '&nbsp;&nbsp;'
    '<span style="color:#DC2626;">■ 일요일</span>',
    unsafe_allow_html=True
)

st.sidebar.divider()

st.sidebar.markdown('**선택된 조회일자**')

st.sidebar.info(
    f'{selected_date.strftime("%Y년 %m월 %d일")} ({weekday})'
)

st.markdown("""
<h1 style="
    text-align: center;
    color: #1E3A5F;
    font-size: 36px;
    margin-bottom: 8px;
">
    서울시 지하철 승하차 인원 분석
</h1>
<p style="
    text-align: center;
    color: #64748B;
    font-size: 16px;
    margin-bottom: 24px;
">
    서울시 OpenAPI 기반 지하철 이용 현황 분석
</p>
""", unsafe_allow_html=True)

with st.expander('📘 프로젝트 설명서 보기 (클릭해 보세요)'):
    st.info("""
    1. **데이터 조회:** 서울 열린데이터광장 OpenAPI로 선택한 일자의 역·노선별 승하차 인원을 불러옵니다.
    2. **주요 분석:** 수집 데이터 품질 확인, 총승객수 요약 통계, 상위 3개 역 순위를 제공합니다.
    3. **시각화 활용:** 상위 10개 역(호선)의 승차·하차·총승객수를 이중축 그래프로 비교할 수 있습니다.
    """)

    st.error('README.md 파일에서 더 자세한 설명을 볼 수 있습니다. (오른쪽 상단 깃허브 아이콘 클릭)')

st.divider()

if not API_KEY:
    st.error('.env 파일에서 인증키를 가져오지 못했습니다.')
    st.stop()

url = f'http://openapi.seoul.go.kr:8088/{API_KEY}/json/CardSubwayStatsNew/1/1000/{use_date}'

try:
    with st.spinner('지하철 승하차 데이터를 불러오는 중입니다.'):

        response = requests.get(
            url,
            headers={'User-Agent': 'Mozilla/5.0'},
            timeout=30
        )

        response.raise_for_status()

        if not response.text.strip():
            st.error('API 서버에서 빈 응답을 반환했습니다.')
            st.stop()

        try:
            result = response.json()

        except requests.exceptions.JSONDecodeError:
            st.error('JSON 데이터 변환에 실패했습니다.')
            st.stop()

        if 'CardSubwayStatsNew' not in result:
            error = result.get('RESULT', {})

            st.error(
                f"API 오류: {error.get('CODE', 'UNKNOWN')}"
            )

            st.error(
                f"오류 내용: {error.get('MESSAGE', '데이터 조회 실패')}"
            )

            st.stop()

        api_data = result['CardSubwayStatsNew']

        if not api_data.get('row'):
            st.warning(f'{use_date}에 해당하는 데이터가 없습니다.')
            st.stop()

        df = pd.DataFrame(api_data['row'])

except requests.exceptions.RequestException:
    st.error('API 요청 중 오류가 발생했습니다.')
    st.stop()

required_columns = [
    'USE_YMD',
    'SBWY_ROUT_LN_NM',
    'SBWY_STNS_NM',
    'GTON_TNOPE',
    'GTOFF_TNOPE'
]

if not all(col in df.columns for col in required_columns):
    st.error('API 응답 데이터의 항목이 올바르지 않습니다.')
    st.write('현재 응답 항목:', df.columns.tolist())
    st.stop()

df = df[required_columns].copy()

df['GTON_TNOPE'] = pd.to_numeric(
    df['GTON_TNOPE'],
    errors='coerce'
)

df['GTOFF_TNOPE'] = pd.to_numeric(
    df['GTOFF_TNOPE'],
    errors='coerce'
)

st.subheader('01. 데이터 기본 정보')

st.caption(
    f'조회일자: {selected_date.strftime("%Y년 %m월 %d일")} ({weekday})'
)

col1, col2, col3 = st.columns(3)

col1.metric(
    '총 수집된 역/노선 수',
    f'{len(df):,}개'
)

col2.metric(
    '결측치',
    f'{df.isnull().sum().sum():,}개'
)

col3.metric(
    '중복 행',
    f'{df.duplicated().sum():,}개'
)

df = df.dropna(
    subset=[
        'SBWY_ROUT_LN_NM',
        'SBWY_STNS_NM',
        'GTON_TNOPE',
        'GTOFF_TNOPE'
    ]
).copy()

if df.empty:
    st.warning('분석할 수 있는 데이터가 없습니다.')
    st.stop()

df['GTON_TNOPE'] = df['GTON_TNOPE'].astype(int)
df['GTOFF_TNOPE'] = df['GTOFF_TNOPE'].astype(int)

df['SBWY_ROUT_LN_NM'] = df['SBWY_ROUT_LN_NM'].astype(str)
df['SBWY_STNS_NM'] = df['SBWY_STNS_NM'].astype(str)

df['총승객수'] = df['GTON_TNOPE'] + df['GTOFF_TNOPE']

st.divider()

st.subheader('02. 총승객수 통계 요약')

col1, col2, col3 = st.columns(3)

col1.metric(
    '최대 총승객수',
    f'{df["총승객수"].max():,}명'
)

col2.metric(
    '최소 총승객수',
    f'{df["총승객수"].min():,}명'
)

col3.metric(
    '평균 총승객수',
    f'{df["총승객수"].mean():,.0f}명'
)

station_total = (
    df.groupby('SBWY_STNS_NM')['총승객수']
    .sum()
    .sort_values(ascending=False)
)

st.divider()

st.subheader('03. 역명별 총승객수 상위 3개 역')

rank_colors = [
    '#1D4ED8',
    '#475569',
    '#64748B'
]

rank_columns = st.columns(3)

for rank, (station, passengers) in enumerate(
    station_total.head(3).items(),
    start=1
):

    rank_columns[rank - 1].markdown(
        f"""
        <div style="
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-top: 4px solid {rank_colors[rank - 1]};
            border-radius: 10px;
            padding: 20px;
            text-align: center;
        ">
            <div style="
                color: {rank_colors[rank - 1]};
                font-size: 15px;
                font-weight: bold;
            ">
                {rank}위
            </div>
            <div style="
                color: #1E293B;
                font-size: 24px;
                font-weight: bold;
                margin-top: 8px;
            ">
                {station}
            </div>
            <div style="
                color: #334155;
                font-size: 22px;
                margin-top: 6px;
            ">
                {passengers:,}명
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

station_line = (
    df.groupby(
        ['SBWY_STNS_NM', 'SBWY_ROUT_LN_NM'],
        as_index=False
    )
    .agg({
        'GTON_TNOPE': 'sum',
        'GTOFF_TNOPE': 'sum',
        '총승객수': 'sum'
    })
    .sort_values('총승객수', ascending=False)
    .head(10)
    .copy()
)

station_line['역명(호선명)'] = (
    station_line['SBWY_STNS_NM']
    + '('
    + station_line['SBWY_ROUT_LN_NM']
    + ')'
)

st.divider()

st.subheader('04. 역명(호선명) 기준 승하차 인원 상위 10개 항목')

display_df = station_line[
    [
        '역명(호선명)',
        'GTON_TNOPE',
        'GTOFF_TNOPE',
        '총승객수'
    ]
].rename(
    columns={
        'GTON_TNOPE': '승차승객수',
        'GTOFF_TNOPE': '하차승객수'
    }
).reset_index(drop=True)

display_df.insert(
    0,
    '순위',
    range(1, len(display_df) + 1)
)

st.dataframe(
    display_df.style.format({
        '승차승객수': '{:,.0f}',
        '하차승객수': '{:,.0f}',
        '총승객수': '{:,.0f}'
    }),
    use_container_width=True,
    hide_index=True,
    height=35 * (len(display_df) + 1) + 5
)

st.caption('단위: 명 | 총승객수 = 승차승객수 + 하차승객수')

st.divider()

st.subheader('05. 승하차 인원 시각화')

fig, ax1 = plt.subplots(figsize=(15, 7))

fig.patch.set_facecolor('white')
ax1.set_facecolor('#F8FAFC')

x = range(len(station_line))

ax1.bar(
    x,
    station_line['총승객수'],
    width=0.65,
    color='#93C5FD',
    edgecolor='#60A5FA',
    linewidth=0.8,
    label='총승객수',
    zorder=2
)

ax1.set_ylabel(
    '총승객수 (명)',
    fontsize=12,
    fontweight='bold',
    labelpad=12
)

ax1.set_xlabel(
    '역명(호선명)',
    fontsize=12,
    labelpad=12
)

ax1.set_xticks(list(x))

ax1.set_xticklabels(
    station_line['역명(호선명)'],
    rotation=35,
    ha='right',
    fontsize=11
)

ax1.yaxis.set_major_formatter(
    StrMethodFormatter('{x:,.0f}')
)

ax1.set_title(
    f'{selected_date.strftime("%Y년 %m월 %d일")} '
    '지하철 역명(호선명) 기준 승하차 인원',
    fontsize=17,
    fontweight='bold',
    pad=25,
    color='#1E293B'
)

ax2 = ax1.twinx()

ax2.plot(
    x,
    station_line['GTON_TNOPE'],
    color='#DC2626',
    marker='o',
    markersize=7,
    linewidth=2.5,
    label='승차승객수',
    zorder=3
)

ax2.plot(
    x,
    station_line['GTOFF_TNOPE'],
    color='#059669',
    marker='s',
    markersize=6,
    linewidth=2.5,
    label='하차승객수',
    zorder=3
)

ax2.set_ylabel(
    '승하차 승객수 (명)',
    fontsize=12,
    fontweight='bold',
    labelpad=12
)

max_passengers = max(
    station_line['GTON_TNOPE'].max(),
    station_line['GTOFF_TNOPE'].max()
)

upper_limit = max(
    140000,
    (int(max_passengers) // 20000 + 1) * 20000
)

ax2.set_ylim(0, upper_limit)

ax2.set_yticks(
    range(0, upper_limit + 1, 20000)
)

ax2.yaxis.set_major_formatter(
    StrMethodFormatter('{x:,.0f}')
)

handles1, labels1 = ax1.get_legend_handles_labels()
handles2, labels2 = ax2.get_legend_handles_labels()

ax1.legend(
    handles1 + handles2,
    labels1 + labels2,
    loc='upper right',
    fontsize=11,
    frameon=True,
    facecolor='white'
)

ax1.set_axisbelow(True)

ax1.grid(
    axis='y',
    linestyle='--',
    color='#CBD5E1',
    alpha=0.7
)

for spine in ax1.spines.values():
    spine.set_color('#CBD5E1')

for spine in ax2.spines.values():
    spine.set_color('#CBD5E1')

plt.tight_layout()

st.pyplot(fig)

plt.close(fig)

st.divider()

st.markdown("""
<p style="
    text-align: center;
    color: #64748B;
    font-size: 13px;
">
    데이터 출처: 서울 열린데이터광장 OpenAPI
    <br>
    서울시 지하철 호선별 역별 승하차 인원 정보
</p>
""", unsafe_allow_html=True)