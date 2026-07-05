# 날씨 검색 웹 페이지 실행 방법

## 파일 구성

- `fetch_today_hourly_weather.py`: Open-Meteo API에서 오늘 시간별 날씨를 조회합니다.
- `plot_today_temperature.py`: 오늘 시간별 기온 그래프를 PNG 파일로 저장합니다.
- `weather_web_app.py`: 위치 검색 웹 페이지를 실행하고, Matplotlib 그래프를 웹 페이지에 표시합니다.

## 필요 조건

- Python 3
- Flask
- Matplotlib

의존성은 `requirements.txt`로 설치할 수 있습니다.

```bash
pip install -r requirements.txt
```

## 실행

터미널에서 프로젝트 폴더로 이동한 뒤 실행합니다.

```bash
cd /Users/singyeongsig/Desktop/agent_demo
python3 weather_web_app.py
```

브라우저에서 아래 주소를 엽니다.

```text
http://127.0.0.1:5000
```

## 사용 방법

1. 입력창에 도시명을 입력합니다. 예: `Seoul`, `Busan`, `Tokyo`
2. `검색` 버튼을 누릅니다.
3. Open-Meteo API에서 오늘 시간별 날씨를 가져옵니다.
4. 페이지에 최저/최고 기온, 최대 강수확률, 현재 시간대 기온, 기온 그래프, 시간별 표가 표시됩니다.

## 참고

- 기본 검색 위치는 `Seoul`입니다.
- 시간대는 `Asia/Seoul` 기준으로 오늘 00시부터 23시까지 조회합니다.
- 그래프 이미지는 서버에서 Matplotlib으로 생성한 뒤 HTML에 직접 포함합니다.
