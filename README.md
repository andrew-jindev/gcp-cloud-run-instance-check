# GCP Cloud Run Instance Checker

이 도구는 **gcloud CLI**를 기반으로 GCP(Google Cloud Platform) 프로젝트 내 Cloud Run 서비스들의 활성 인스턴스 수를 모니터링하고, 설정된 최소 기대치(`expectedMinInstances`)와 비교하여 상태를 체크합니다.

## 작동 방식

이 도구는 내부적으로 `gcloud` 명령어를 사용하여 인증 토큰을 생성하고, Google Monitoring API (Stackdriver)에 HTTP 요청을 보내 지표를 수집합니다. 별도의 서비스 계정 키 파일 없이 현재 로그인이 활성화된 사용자의 권한을 그대로 사용합니다.

## 주요 기능

- `target.json`에 설정된 여러 프로젝트와 서비스들을 한 번에 체크
- GCP Monitoring API를 통한 실시간 활성 인스턴스 수 조회
- 체크 결과를 타임스탬프가 포함된 JSON 파일로 저장 (`check_result_YYYYMMDD_HHMMSS.json`)
- 세분화된 상태 표시 (NORMAL, LOW, ALERT) 및 이모지 출력

## 사전 요구 사항

- **Python 3.6+**
- **Google Cloud SDK (gcloud CLI)**
- **GCP 권한**: 모니터링 데이터를 조회할 수 있는 권한(`roles/monitoring.viewer`)이 필요합니다.

## 설정 방법

### 1. target.json 설정

체크할 프로젝트와 서비스 정보를 `target.json` 파일에 정의합니다. `target.json.example` 파일을 복사하여 사용할 수 있습니다.

```bash
cp target.json.example target.json
```

그 후 `target.json` 내용을 환경에 맞게 수정합니다.

- `projectId`: GCP 프로젝트 ID
- `region`: 기본 리전 (서비스별로 다를 경우 서비스 내부에 `region` 추가 가능)
- `cloudRuns`: 체크 대상 서비스 리스트
  - `name`: Cloud Run 서비스 이름
  - `expectedMinInstances`: 정상 상태로 간주할 최소 인스턴스 수

## 실행 방법

### 1. gcloud CLI 인증

스크립트 실행 전 반드시 `gcloud` CLI를 통해 인증이 완료되어야 합니다. 모니터링 데이터를 조회할 수 있는 권한(`roles/monitoring.viewer` 등)이 있는 계정으로 로그인해 주세요.

```bash
# GCP 계정 로그인
gcloud auth login
```

본 스크립트는 `gcloud auth print-access-token`을 호출하여 현재 활성화된 세션의 액세스 토큰을 자동으로 가져와 사용합니다. 별도의 서비스 계정 키 파일이나 `application-default login` 없이도 현재 CLI 로그인 상태를 기반으로 작동합니다.

### 2. 스크립트 실행

제공된 쉘 스크립트를 사용하여 실행합니다.

```bash
./run_check.sh
```

또는 파이썬 스크립트를 직접 실행할 수 있습니다.

```bash
python3 check_instances.py
```

## 결과 확인

실행이 완료되면 `check_result_YYYYMMDD_HHMMSS.json`과 같은 형식의 결과 파일이 생성됩니다.

### 상태 구분 및 이모지

- **NORMAL (✅)**: 현재 활성 인스턴스 수와 기대치가 일치하는 경우
- **LOW (⚠️)**: 현재 활성 인스턴스 수가 기대치보다 **낮은** 경우
- **ALERT (🚨)**: 현재 활성 인스턴스 수가 기대치보다 **높은** 경우 (오버 스케일링 등 주의 필요)

### 결과 예시

```json
[
  {
    "projectId": "prd-pasta-jp",
    "checkTime": "2026-02-09 14:37:13",
    "results": [
      {
        "name": "run-prd-pasta-jp-api",
        "region": "asia-northeast1",
        "currentActiveInstances": 1,
        "expectedMinInstances": 1,
        "status": "NORMAL",
        "statusEmoji": "✅"
      },
      {
        "name": "run-prd-notification-jp-api",
        "region": "asia-northeast1",
        "currentActiveInstances": 0,
        "expectedMinInstances": 1,
        "status": "LOW",
        "statusEmoji": "⚠️"
      }
    ]
  }
]
```
