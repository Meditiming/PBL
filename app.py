# ============================================================
# B반 워킹데이터 · PBL 대시보드 v1
# 질문: 걷기 실천율이 높은 시군구일수록 비만율은 낮을까?
# 출처: 질병관리청 「지역사회건강조사」 2023~2025, KOSIS 국가통계포털
# ============================================================
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------- 1. 페이지 설정 (맨 처음에 와야 함) ----------
st.set_page_config(page_title="걷기 실천율과 비만율", page_icon="🚶", layout="wide")


# ---------- 2. 데이터 읽기 ----------
@st.cache_data
def load_data():
    """merged.csv를 한 번만 읽어 저장해 둔다."""
    return pd.read_csv("merged.csv", encoding="utf-8-sig")


# ---------- 3. 함수 (필터 · KPI · 차트) ----------
def filter_data(df, years, sidos, drink_range):
    """사이드바 필터 조건대로 행을 고른다. (연도, 시도, 고위험음주율 범위)"""
    low, high = drink_range
    cond = (
        df["연도"].isin(years)
        & df["시도"].isin(sidos)
        & df["고위험음주율"].between(low, high)
    )
    return df[cond]


def kpi(f):
    """핵심 숫자 3개를 돌려준다. 빈 데이터면 0을 돌려준다."""
    if len(f) == 0:
        return {"지역 수": 0, "평균 비만율": 0.0, "평균 걷기 실천율": 0.0}
    return {
        # 같은 시군구가 여러 해에 나와도 한 번만 세도록 시도 + 시군구 조합의 개수를 센다.
        "지역 수": int(f[["시도", "시군구"]].drop_duplicates().shape[0]),
        "평균 비만율": round(float(f["비만율"].mean()), 1),
        "평균 걷기 실천율": round(float(f["걷기실천율"].mean()), 1),
    }


def chart_sido_bar(f):
    """근거 1: 시도별 평균 비만율 막대 그래프."""
    g = f.groupby("시도", as_index=False)["비만율"].mean().round(1).sort_values("비만율")
    fig = px.bar(g, x="시도", y="비만율", text="비만율", title="근거 1 · 시도별 평균 비만율 (%)")
    fig.update_layout(xaxis_title="", yaxis_title="평균 비만율 (%)")
    return fig


def chart_scatter(f):
    """근거 2: 걷기 실천율과 비만율 산점도. 점 색은 고위험음주율, 추세선과 상관계수를 함께 보여 준다."""
    title = "근거 2 · 걷기 실천율과 비만율"
    can_fit = len(f) >= 3 and f["걷기실천율"].nunique() > 1
    if can_fit:
        r = f["걷기실천율"].corr(f["비만율"])
        title += f" (상관계수 r = {r:.2f})"
    fig = px.scatter(
        f, x="걷기실천율", y="비만율", color="고위험음주율",
        hover_data=["시도", "시군구", "연도"], color_continuous_scale="OrRd", title=title,
    )
    if can_fit:
        slope, intercept = np.polyfit(f["걷기실천율"], f["비만율"], 1)
        xs = np.array([f["걷기실천율"].min(), f["걷기실천율"].max()])
        fig.add_scatter(x=xs, y=slope * xs + intercept, mode="lines", name="추세선",
                        line=dict(color="black", dash="dash"))
    fig.update_layout(xaxis_title="걷기 실천율 (%)", yaxis_title="비만율 (%)",
                      legend=dict(orientation="h", y=-0.25))
    return fig


def chart_trend(f):
    """근거 3: 연도별 평균 비만율과 걷기 실천율 선 그래프."""
    g = f.groupby("연도", as_index=False)[["비만율", "걷기실천율"]].mean().round(1)
    long = g.melt(id_vars="연도", var_name="지표", value_name="평균(%)")
    fig = px.line(long, x="연도", y="평균(%)", color="지표", markers=True, title="근거 3 · 연도별 추이")
    fig.update_xaxes(dtick=1)
    fig.update_layout(legend=dict(orientation="h", y=-0.25))
    return fig


# ---------- 4. 화면 ----------
df = load_data()

# 4-1. 제목 = 우리 팀 질문
st.title("걷기 실천율이 높은 시군구일수록 비만율은 낮을까?")
st.caption("B반 워킹데이터 · 자료: 질병관리청 「지역사회건강조사」 2023~2025 (KOSIS 국가통계포털)")

# 4-2. 사이드바 필터 3개
st.sidebar.header("필터")
all_years = sorted(df["연도"].unique().tolist())
all_sidos = sorted(df["시도"].unique().tolist())
years = st.sidebar.multiselect("연도 선택", all_years, default=all_years)
sidos = st.sidebar.multiselect("시도 선택", all_sidos, default=all_sidos)
d_min = int(np.floor(df["고위험음주율"].min()))
d_max = int(np.ceil(df["고위험음주율"].max()))
drink_range = st.sidebar.slider("고위험음주율 범위 (%)", d_min, d_max, (d_min, d_max))

f = filter_data(df, years, sidos, drink_range)

# 4-3. 필터 결과가 0행이면 안내하고 멈춤
if len(f) == 0:
    st.warning("조건에 맞는 지역이 없습니다. 사이드바의 필터를 다시 골라 주세요.")
    st.stop()

# 4-4. KPI 3개
k = kpi(f)
c1, c2, c3 = st.columns(3)
c1.metric("선택한 지역 수", f"{k['지역 수']}곳")
c2.metric("평균 비만율", f"{k['평균 비만율']}%")
c3.metric("평균 걷기 실천율", f"{k['평균 걷기 실천율']}%")

# 4-5. 차트 (근거 1 → 근거 2 · 3)
st.plotly_chart(chart_sido_bar(f), width="stretch")
left, right = st.columns(2)
left.plotly_chart(chart_scatter(f), width="stretch")
right.plotly_chart(chart_trend(f), width="stretch")

# 4-6. 데이터 보기 (접기)
with st.expander("데이터 보기"):
    st.dataframe(f, width="stretch", hide_index=True)
