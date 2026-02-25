import pandas as pd


def save_to_excel(df: pd.DataFrame, output_path: str):
    """
    Pre-QC 결과를 엑셀(xlsx)로 저장하는 함수
    """
    df.to_excel(output_path, index=False)
