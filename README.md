# Odds AI Pro — Render 무료 배포판

GitHub 저장소를 Render에 연결해 무료 Web Service로 배포하는 프로젝트입니다.

## 1. GitHub에 업로드

1. GitHub에서 새 저장소를 만듭니다.
2. 이 ZIP 파일의 압축을 풉니다.
3. 압축 안의 파일을 저장소 최상위 폴더에 모두 업로드합니다.
4. `Dockerfile`, `render.yaml`, `app.py`가 같은 위치에 있어야 합니다.

## 2. Render에 배포

### 가장 쉬운 방법: Blueprint

1. Render에 로그인합니다.
2. `New +` → `Blueprint`를 선택합니다.
3. GitHub 저장소를 연결합니다.
4. 저장소의 `render.yaml`이 자동으로 감지됩니다.
5. `Apply`를 누릅니다.
6. 빌드가 끝나면 `https://...onrender.com` 주소가 생성됩니다.

### Blueprint가 보이지 않을 때

1. `New +` → `Web Service`
2. GitHub 저장소 선택
3. Runtime은 `Docker`
4. Instance Type은 `Free`
5. Health Check Path는 `/`
6. Create Web Service

별도의 Build Command와 Start Command는 입력하지 않습니다. Dockerfile이 처리합니다.

## 포함 기능

- 한 경기 캡처 최대 10장
- OpenCV 이미지 전처리
- Tesseract OCR
- 1X2 / AH / O-U / 변동 이력 분류
- 추출값 직접 수정
- Pinnacle / Average / 초기 / 현재 배당 분석
- Steam / Sharp / RLM / Trap
- 경기 흐름과 예상 스코어
- 최종 추천 최대 3개
- EV / Edge / Kelly / 추천금액
- JSON / CSV 다운로드

## 무료 Render의 제한

- 일정 시간 요청이 없으면 서비스가 절전됩니다.
- 다음 접속 때 재시작되므로 첫 화면이 열리기까지 시간이 걸릴 수 있습니다.
- 무료 인스턴스의 로컬 파일은 영구 저장용으로 적합하지 않습니다.
- 개인 분석과 테스트 용도로 사용하십시오.

## 로컬 실행

```bash
python -m pip install -r requirements.txt
python app.py
```

로컬 PC에는 Tesseract OCR이 설치되어 있어야 합니다.
