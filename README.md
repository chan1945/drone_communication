# 드론 통신 컨테이너

이 브랜치는 빌드와 실행에 Ubuntu 24.04 이미지를 사용합니다.

Linux 호스트에서 Docker Engine과 Compose를 사용합니다. 호스트에서 USB 별칭을 미리 설정하고 지상국 두 곳으로 가는 네트워크 경로를 준비합니다. USB 보드를 연결하기 전에도 실행할 수 있습니다.

```bash
docker compose up -d --build
docker compose logs -f
```

Docker 서비스가 부팅 시 시작되면 생성된 컨테이너도 자동으로 시작합니다. 수동으로 중지한 경우에는 `docker compose up -d`로 다시 시작합니다. 중지하려면 `docker compose down`을 실행합니다.

| 프로그램 | 호스트 장치 | 속도 |
| --- | --- | --- |
| MAVLink Router | /dev/pixhawk_mavlink | 921600 bps |
| Micro XRCE-DDS Agent v2.4.3 | /dev/pixhawk_dds | 921600 bps |

MAVLink Router는 100.73.40.80과 100.71.165.38에 UDP 14550으로 전송합니다. 포트를 변경하려면 `MAVLINK_PORT=14551 docker compose up -d`처럼 실행합니다.

Compose는 호스트의 /dev를 컨테이너의 /host-dev에 읽기 전용으로 마운트합니다. 이 경로에서 USB 재연결로 바뀐 별칭을 확인하고 ttyUSB(188)와 ttyACM(166) 장치에 읽기·쓰기를 허용합니다. 장치 상태는 0.2초마다 확인합니다. 장치가 그대로인데 프로그램이 종료되면 1초 후 다시 실행합니다.

## 가상 UART 검증

이미지 빌드 후 아래 명령으로 격리된 컨테이너에서 가상 UART를 생성해 두 프로그램의 독립 실행, 재연결, 프로세스 재시작 및 종료를 확인합니다.

```bash
docker run --rm -i --network none --entrypoint python3 drone-communication - < test_serial.py
```

실기에서는 두 보드를 하나씩 연결해 QGroundControl의 텔레메트리와 DDS 토픽 수신을 확인합니다. 각 보드를 번갈아 분리해 다른 쪽의 수신이 유지되는지 확인하고, 다시 연결한 뒤 해당 통신과 RTK 보정 데이터 수신이 복구되는지 확인합니다.
