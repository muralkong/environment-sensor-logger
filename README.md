# 환경센서 데이터 로거

<!-- generated-demo-preview -->
![실행 결과 미리보기](docs/preview.svg)

**실행 결과:** [예제 보고서](examples/demo/report.html) · **실행/EXE 빌드:** [BUILDING.md](BUILDING.md)

보고서는 저장소를 내려받은 뒤 브라우저로 열면 됩니다. 그림은 포함된 합성 데이터 또는 설계 예제의 실제 계산 결과입니다.
<!-- end-generated-demo-preview -->

UNO R4 + TMP36 아날로그 온도 센서의 측정 CSV를 분석하고, 고온 경보·센서 오류·시간 공백을 표시하는 프로젝트입니다. **합성 샘플만으로 실행할 수 있는 PC 프로그램**, **시리얼 수집 프로그램**, **UNO R4 대상 펌웨어 소스**를 제공합니다.

## 먼저 실행하기

Python 3.10 이상. 데모와 CSV 분석에는 외부 패키지가 필요 없습니다.

```bash
python app.py --demo --output output
python app.py --input sample_data/sensor_log.csv --config sample_data/config.json --output custom_output
python -m unittest discover -s tests -v
```

브라우저에서 `output/report.html`을 열면 결과를 확인할 수 있습니다. `samples.csv`, `analyzed.csv`, `results.json`도 생성됩니다.

## 데이터와 계산

필수 CSV 열은 `time_s,raw_adc,status`입니다. 펌웨어가 추가로 내보내는 `temp_c`는 참고용이며 PC에서는 **raw ADC와 설정된 기준전압으로 다시 계산**합니다. 시각은 초 단위, 0 이상, 유한, 엄격한 증가여야 합니다. 중복 시각이나 보드 재시작에 따른 역행은 파일을 분리해야 합니다.

- `V = raw_adc × Vref / (2^bits − 1)`
- `T[°C] = (V − 0.500) / 0.010`
- 기본 ADC 설정: 14비트, 기준전압 가정 5.0 V.
- 예: 25 °C에 대응하는 이상 출력 0.750 V → ADC 약 2457.

ADC 변환은 끝점 기준 선형 근사입니다. 정밀 측정에서는 실제 기준전압, ADC 특성, 센서 편차를 측정·교정해야 합니다. 기본 온도 유효 범위는 TMP36의 −40~125 °C입니다. 범위를 벗어나거나 firmware 상태가 `OK`가 아니면 정상 온도로 해석하지 않습니다.

## 상태 처리

| 항목 | 기본 설정과 동작 |
|---|---|
| 고온 발생 | 35 °C 이상을 3 s 연속 관찰 |
| 고온 복귀 | 33 °C 이하를 5 s 연속 관찰 |
| 시간 공백 | 샘플 간격이 2.5 s를 초과 |
| 센서 오류 | ADC 파싱/범위/온도 유효 범위 오류 또는 firmware 상태 오류 |
| 오류·공백 이후 | 발생/복귀 대기 타이머 초기화, 이미 활성화된 고온 경보는 유지 |

수치 임계값은 **데모 환경 모니터링 정책**입니다. 온도 경보와 센서 상태는 독립적으로 저장합니다. 파일 분석에서 공백은 다음 샘플이 도착한 시점에 알 수 있으므로, 데이터가 전혀 오지 않는 동안 동작하는 실시간 watchdog과는 구분합니다.

기본 샘플에는 301초 중 7개 시각 누락, 6개 센서 범위 오류, 2번의 고온 구간이 포함됩니다. 294개 샘플에 대한 경보 발생/해제와 공백 1건을 재현합니다.

## 실제 센서 연결 준비

대상: **Arduino UNO R4 Minima 또는 UNO R4 WiFi + TMP36**. Arduino IDE에서 해당 보드 패키지를 설치하고 `firmware/environment_sensor_logger/environment_sensor_logger.ino`를 엽니다.

| 신호 | 연결 개념 |
|---|---|
| TMP36 +VS | 보드 5 V |
| TMP36 GND | 보드 GND |
| TMP36 VOUT | 보드 A0 |
| 전원 바이패스 | TMP36 전원-GND 가까이에 0.1 µF |

TMP36의 패키지마다 핀 배치가 다르므로 **실제 부품의 데이터시트 핀 배열**을 확인합니다. `ADC_VREF_V`를 교정한 기준전압으로 맞추고 PC 설정의 `vref_v`도 동일하게 설정합니다. 단선된 아날로그 입력이 유효 범위처럼 떠 있을 수 있으므로 현재 범위 검사만으로 모든 단선 고장을 검출한다고 볼 수 없습니다.

펌웨어는 1초 간격으로 8회 ADC 평균값을 출력합니다. `millis()`의 unsigned 차분을 누적해 주기적인 오버플로를 처리하지만, 보드 재시작은 새 측정 세션으로 취급합니다.

## 선택: 시리얼 데이터 수집

데모에는 필요하지 않으며 실제 보드를 연결했을 때 사용합니다.

```bash
python -m pip install -r requirements-hardware.txt
python capture_serial.py --port COM5 --seconds 60 --output captured.csv
python app.py --input captured.csv --output output
```

Linux 포트 예시는 `/dev/ttyACM0`입니다. 시리얼 수집기는 펌웨어의 출력만 읽고 제어 명령을 보내지 않습니다. 포트를 여는 과정에서 보드가 리셋될 수 있습니다. 수집 중 시각 역행이 발생하면 파일을 섞지 않고 종료합니다.

## 검증 범위

PC 변환/분석 로직과 합성 데모는 단위시험 및 실행으로 확인했습니다. **Arduino 코어를 사용한 빌드, 보드 업로드, 실센서 교정/측정, 실제 COM 포트 수집은 이 제작 환경에서 수행하지 않았습니다.** 이 구분을 유지한 상태로 포트폴리오에 소개하십시오.

## 공식 근거자료

- [Arduino UNO R4 WiFi ADC Resolution](https://docs.arduino.cc/tutorials/uno-r4-wifi/adc-resolution/): 14비트 ADC 설정.
- [Arduino UNO R4 Minima ADC Resolution](https://docs.arduino.cc/tutorials/uno-r4-minima/adc-resolution/): `analogReadResolution(14)` 사용.
- [Analog Devices TMP36 제품 정보](https://www.analog.com/en/products/tmp36.html)
- [Analog Devices TMP35/TMP36/TMP37 데이터시트](https://www.analog.com/media/en/technical-documentation/data-sheets/TMP35_36_37.pdf): TMP36의 전압-온도 특성, 범위, 전원 및 배치 지침.

## 자동 검증과 Windows 실행 파일

`main`에 push하면 [Linux 시험·데모](https://github.com/muralkong/environment-sensor-logger/actions/workflows/test.yml)와 [Windows EXE 빌드](https://github.com/muralkong/environment-sensor-logger/actions/workflows/windows-exe.yml)가 실행됩니다. Windows 워크플로는 단위시험 → EXE 빌드 → EXE 명령줄 데모 실행을 거칩니다. 실제 성공 여부는 해당 Actions 실행 결과에서 확인합니다.

성공한 Windows 실행의 **Artifacts**에서 `environment-sensor-logger-windows` ZIP을 내려받아 전체를 압축 해제하고 `dist/run_demo_windows.bat`을 실행합니다. 결과물 보관 기간은 14일이며, 소스 실행과 직접 재빌드 방법은 [BUILDING.md](BUILDING.md)에 있습니다.
