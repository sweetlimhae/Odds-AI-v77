
from __future__ import annotations

from pathlib import Path
from typing import Any

import gradio as gr
import pandas as pd

from analyzer import analyze_match, empty_ah, empty_history, empty_ou, empty_one_x_two
from ocr_engine import extract_session


CSS = """
.gradio-container {max-width: 1250px !important;}
.hero {padding: 18px; border: 1px solid #2f6d63; border-radius: 18px;}
.note {font-size: 0.92rem; opacity: 0.82;}
"""


def scan_images(files: list[str] | None):
    if not files:
        return (
            [],
            empty_one_x_two(),
            empty_ah(),
            empty_ou(),
            empty_history(),
            "사진을 먼저 올려주세요.",
        )

    files = files[:10]
    result = extract_session(files)
    gallery = [(path, label) for path, label in result["gallery"]]

    status = (
        f"분석 완료: 1X2 {result['counts']['one_x_two']}개, "
        f"AH {result['counts']['ah']}개, "
        f"O/U {result['counts']['ou']}개, "
        f"변동 이력 {result['counts']['history']}개. "
        "OCR 값은 반드시 확인하고 수정한 뒤 종합 분석을 실행하세요."
    )
    return (
        gallery,
        result["one_x_two"],
        result["ah"],
        result["ou"],
        result["history"],
        status,
    )


def run_analysis(
    match_name: str,
    sport: str,
    bankroll: float,
    max_stake: float,
    one_x_two: pd.DataFrame,
    ah: pd.DataFrame,
    ou: pd.DataFrame,
    history: pd.DataFrame,
):
    report, market_df, export_data = analyze_match(
        match_name=match_name,
        sport=sport,
        bankroll=float(bankroll or 100000),
        max_stake_pct=float(max_stake or 3),
        one_x_two=one_x_two,
        ah=ah,
        ou=ou,
        history=history,
    )

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    json_path = out_dir / "odds_ai_report.json"
    csv_path = out_dir / "odds_ai_markets.csv"

    json_path.write_text(
        __import__("json").dumps(export_data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    market_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    return report, market_df, str(json_path), str(csv_path)


with gr.Blocks(css=CSS, title="Odds AI Pro") as demo:
    gr.Markdown(
        """
        # Odds AI Pro — 경기 단위 종합 분석
        여러 장의 BMBETS 캡처를 **한 경기**로 묶고, 1X2·아시안 핸디캡·오버/언더·Pinnacle·배당 변동을 연결해 최종 리포트를 생성합니다.
        """
    )

    with gr.Row():
        match_name = gr.Textbox(label="경기명", placeholder="홈팀 vs 원정팀")
        sport = gr.Dropdown(
            choices=["soccer", "baseball", "basketball", "volleyball", "icehockey"],
            value="soccer",
            label="종목",
        )
        bankroll = gr.Number(value=100000, label="기준 자금")
        max_stake = gr.Number(value=3, label="최대 단일 배팅 %")

    with gr.Row():
        image_files = gr.File(
            label="한 경기 캡처 업로드 — 최대 10장",
            file_count="multiple",
            file_types=["image"],
            type="filepath",
        )
        gallery = gr.Gallery(
            label="캡처 자동 분류",
            columns=3,
            height=360,
        )

    scan_button = gr.Button("캡처 자동 추출", variant="primary")
    scan_status = gr.Markdown("사진을 올린 후 자동 추출을 누르세요.", elem_classes=["note"])

    gr.Markdown("## 추출값 확인 및 수정")
    with gr.Tabs():
        with gr.Tab("1X2"):
            one_x_two = gr.Dataframe(
                value=empty_one_x_two(),
                headers=["구분", "홈", "무", "원정"],
                datatype=["str", "number", "number", "number"],
                interactive=True,
                label="현재·Pinnacle·Average·초기배당·대중비율",
            )
        with gr.Tab("아시안 핸디캡"):
            ah = gr.Dataframe(
                value=empty_ah(),
                headers=[
                    "라인", "홈", "원정", "Pin 홈", "Pin 원정",
                    "Avg 홈", "Avg 원정", "초기 홈"
                ],
                datatype=["number"] * 8,
                interactive=True,
                label="AH 시장",
            )
        with gr.Tab("오버/언더"):
            ou = gr.Dataframe(
                value=empty_ou(),
                headers=[
                    "기준점", "Over", "Under", "Pin O", "Pin U", "Avg O", "Avg U"
                ],
                datatype=["number"] * 7,
                interactive=True,
                label="O/U 시장",
            )
        with gr.Tab("변동 이력"):
            history = gr.Dataframe(
                value=empty_history(),
                headers=["시간", "방향", "배당", "변화량"],
                datatype=["str", "str", "number", "number"],
                interactive=True,
                label="시간대별 배당 변동",
            )

    analyze_button = gr.Button("AI 종합 리포트 생성", variant="primary")

    report = gr.Markdown(elem_classes=["hero"])
    market_table = gr.Dataframe(
        label="시장별 세부 평가",
        interactive=False,
        wrap=True,
    )

    with gr.Row():
        json_file = gr.File(label="JSON 리포트")
        csv_file = gr.File(label="CSV 시장 데이터")

    scan_button.click(
        fn=scan_images,
        inputs=[image_files],
        outputs=[gallery, one_x_two, ah, ou, history, scan_status],
    )

    analyze_button.click(
        fn=run_analysis,
        inputs=[
            match_name,
            sport,
            bankroll,
            max_stake,
            one_x_two,
            ah,
            ou,
            history,
        ],
        outputs=[report, market_table, json_file, csv_file],
    )


if __name__ == "__main__":
    import os

    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("PORT", "10000")),
        show_error=True,
    )
