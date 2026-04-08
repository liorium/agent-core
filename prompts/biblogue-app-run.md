# Biblogue 앱 실행 프롬프트

**Last Verified:** 2026-03-23

## 목적

Biblogue Flutter 앱을 Android 에뮬레이터에서 실행하고, 앱 세션을 `tmux`로 유지한다.

## 프롬프트

다음 절차로 Biblogue 앱을 실행해.

### 작업 디렉터리

`/mnt/c/Users/USER/workspace/projects/biblogue`

### 실행 순서

1. 먼저 현재 Flutter 타깃과 에뮬레이터 상태를 확인한다.
   - `flutter-ps devices`
   - `flutter-ps emulators`
   - 필요하면 `adb devices`

2. Android 에뮬레이터는 기본적으로 `Pixel_7`을 사용해 실행한다.
   - `flutter-ps emulators --launch Pixel_7`

3. 에뮬레이터가 adb에 붙을 때까지 기다린다.
   - `adb wait-for-device`

4. 앱 실행 대상이 실제로 잡혔는지 다시 확인한다.
   - `adb devices`
   - `flutter-ps devices`
   - 기대 결과: Android 에뮬레이터가 `emulator-5554` 같은 device id로 보인다.

5. 앱은 장시간 유지해야 하므로 `tmux` 세션 `biblogue-app`에서 실행한다.
   - `tmux new-session -d -s biblogue-app -c /mnt/c/Users/USER/workspace/projects/biblogue`
   - `tmux send-keys -t biblogue-app "flutter-ps run -d emulator-5554" Enter`

6. 약간 기다린 뒤 `tmux` 출력으로 실제 실행 여부를 검증한다.
   - `tmux capture-pane -p -t biblogue-app -S -200`

### 성공 기준

아래와 같은 로그가 보이면 성공으로 본다.

- `Launching lib/main.dart on ...`
- `Built build\\app\\outputs\\flutter-apk\\app-debug.apk`
- `Installing build\\app\\outputs\\flutter-apk\\app-debug.apk`
- `Syncing files to device ...`
- `Flutter run key commands.`
- `A Dart VM Service on ... is available at:`

### 후속 작업

- 코드 변경 후에는 같은 `tmux` 세션에서 hot reload(`r`) 또는 hot restart(`R`)로 실행 중 앱에 반영한다.
- 세션에 붙으려면 `tmux attach -t biblogue-app`을 사용한다.

### 주의

- 에뮬레이터 이름은 `Pixel_7`로 실행했더라도 실제 기기 이름은 `sdk gphone64 x86 64`처럼 보일 수 있다. 검증은 이름보다 device id(`emulator-5554`) 기준으로 한다.
- Android 에뮬레이터가 보이지 않으면 없는 척 추정하지 말고 `flutter-ps emulators`와 `flutter-ps devices`의 실제 출력으로 막힌 지점을 보고한다.
