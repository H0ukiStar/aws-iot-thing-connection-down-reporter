import json
from time import sleep
from network import WLAN, STA_IF
from machine import Pin, PWM, reset
from ssl import SSLContext, PROTOCOL_TLS_CLIENT
from asyncio import (
    run,
    Loop,
    sleep_ms,
    get_event_loop,
)

from umqtt.simple import MQTTClient


class LED:
    """
    LEDの制御を行うクラス。

    PWMを使用してLEDの明るさを制御します。
    """

    def __init__(self) -> None:
        """
        LEDインスタンスを初期化します。

        初期状態では明るさ0で初期化され、
        PWMオブジェクトを作成してLEDを制御可能にします。

        Attributes
        ----------
        _led_pin : int
            LEDが接続されているGPIOピン番号
        _led_frequency : int
            LEDのPWM周波数
        _brightness_min_value : int
            LEDの明るさの最小値
        _brightness_max_value : int
            LEDの明るさの最大値
        _brightness : int
            現在の明るさ（0-100）
        _led : PWM
            LED制御用のPWMオブジェクト
        """
        self._led_pin: int = 1  # Your LED GPIO Pin Number Here
        self._led_frequency: int = 1000
        self._brightness_min_value: int = 0
        self._brightness_max_value: int = 100

        self._brightness: int = 0
        self._led: PWM = PWM(Pin(self._led_pin), freq=self._led_frequency)
        self._set_duty(self._brightness)

    def _clamp(self, value: int) -> int:
        """
        値を明るさの有効範囲内にクランプします。

        Parameters
        ----------
        value : int
            クランプする値

        Returns
        -------
        int
            _brightness_min_valueから_brightness_max_valueの範囲にクランプされた値
        """
        return int(max(self._brightness_min_value, min(self._brightness_max_value, value)))

    def _set_duty(self, duty: int) -> None:
        """
        PWMのデューティ比を設定します。

        Parameters
        ----------
        duty : int
            デューティ比（0-100のパーセンテージ）
        """
        self._led.duty_u16(int(65535 * self._clamp(duty) / 100))

    def get_brightness(self) -> int:
        """
        現在の明るさを取得します。

        Returns
        -------
        int
            現在の明るさ（0-100）
        """
        return self._brightness

    def set_brightness(self, brightness: int) -> None:
        """
        明るさを設定します。

        Parameters
        ----------
        brightness : int
            設定する明るさ（0-100）。範囲外の値は自動的にクランプされます。
        """
        self._brightness = self._clamp(brightness)

    async def routine(self): # -> Coroutine
        """
        LEDの動作を制御する非同期コルーチン。
        """
        while True:
            self._set_duty(self._brightness)
            await sleep_ms(50) # 50ms


class IoTLight:
    """
    IoTLightのメインクラス。

    Wi-Fi接続、MQTT通信、デバイスシャドウとの同期、LED制御を統合的に管理します。
    """

    def __init__(self) -> None:
        """
        IoTLightを初期化します。

        Attributes
        ----------
        _thing_name : str
            AWS IoT Coreへの接続に使用するThingの名前
        _iot_core_endpoint : str
            AWS IoT CoreのMQTTエンドポイント
        _heartbeat_interval : int
            MQTTハートビートの送信間隔（秒）
        _wlan : WLAN
            Wi-Fi接続を管理するWLANインスタンス
        _mqtt_client : MQTTClient
            MQTT通信を管理するMQTTClientインスタンス
        _led : LED
            LED制御を管理するLEDインスタンス
        """
        self._thing_name: str = "Your ThingName Here"
        self._iot_core_endpoint: str = "Your IoT Core Endpoint Here"
        self._heartbeat_interval: int = 5

        self._wlan: WLAN = self._create_wlan()
        self._mqtt_client: MQTTClient = self._create_mqtt_client()
        self._led: LED = LED()

    def _create_wlan(self) -> WLAN:
        """
        WLANインスタンスを作成します。

        Returns
        -------
        WLAN
            WLANインスタンス
        """
        return WLAN(STA_IF)

    def _create_mqtt_client(self) -> MQTTClient:
        """
        MQTTClientインスタンスを作成します。

        Returns
        -------
        MQTTClient
            MQTTClientインスタンス
        """
        ssl_context: SSLContext = SSLContext(PROTOCOL_TLS_CLIENT)
        ssl_context.load_cert_chain("/certs/certificate.der", "/certs/private.der")

        return MQTTClient(
            self._thing_name,
            self._iot_core_endpoint,
            keepalive=self._heartbeat_interval * 3,
            ssl=ssl_context
        )

    def execute(self) -> None:
        """
        IoTLightのエントリーポイント。

        Wi-Fi接続、IoT Core接続、非同期ルーチンの開始を順に実行します。
        エラーが発生した場合は、デバイスをリセットします。
        """
        try:
            self._connect_wifi()
            self._connect_iot_core()
            self._subscribe_shadow_update_delta()
            run(self._start_routines())
        except Exception as e:
            print(f"fatal error: {e}")
            sleep(1)
            reset()

    def _connect_wifi(self) -> None:
        """
        Wi-Fiに接続します。

        設定ファイルからSSIDとキーを取得し、Wi-Fiネットワークに接続します。
        """
        ssid: str = "Your SSID Here"
        key: str = "Your WiFi Key Here"

        self._wlan.active(True)

        if not self._wlan.isconnected():
            print("connecting to wifi...")
            self._wlan.connect(ssid, key)
            while not self._wlan.isconnected():
                pass
        print("connected to wifi:", self._wlan.ifconfig())

    async def _check_and_reconnect_wifi(self): # -> Coroutine
        """
        Wi-Fi接続を監視し、切断時に再接続する非同期コルーチン。

        60秒ごとにWi-Fi接続状態を確認し、切断されている場合は再接続を試みます。
        """
        while True:
            await sleep_ms(60 * 1000) # 60 seconds

            if self._wlan.isconnected():
                return

            print("wifi disconnected")
            self._connect_wifi()

    def _connect_iot_core(self) -> None:
        """
        AWS IoT Coreに接続します。
        """
        print("connecting to iot core...")
        self._mqtt_client.connect()
        print("connected to iot core")

    def _report_device_shadow(self, brightness: int) -> None:
        """
        デバイスシャドウに現在の状態を報告します。

        Parameters
        ----------
        brightness : int
            現在の明るさ
        """
        shadow: dict = {
            "brightness": brightness,
            "connected": True
        }
        self._mqtt_client.publish(
            f"$aws/things/{self._thing_name}/shadow/update",
            json.dumps({
                "state": {
                    "reported": shadow
                }
            }).encode()
        )

    def _subscribe_shadow_update_delta(self) -> None:
        """
        デバイスシャドウの差分更新をサブスクライブします。

        シャドウの差分を受信したときに、明るさを更新し、
        新しい状態をレポートします。
        """
        def report_device_shadow(topic: bytes, message: bytes) -> None:
            """
            デバイスシャドウの差分を処理します。

            明るさを更新し、新しい状態をデバイスシャドウに報告します。

            Parameters
            ----------
            topic : bytes
                受信したトピック
            message : bytes
                受信したメッセージ
            """
            delta: dict = json.loads(message.decode())["state"]

            if "brightness" in delta:
                brightness: int = delta["brightness"]
                self._led.set_brightness(brightness)
            else:
                brightness: int = self._led.get_brightness()

            self._report_device_shadow(brightness)

        self._mqtt_client.set_callback(report_device_shadow)
        self._mqtt_client.subscribe(f"$aws/things/{self._thing_name}/shadow/update/delta")
        self._report_device_shadow(self._led.get_brightness())

    async def _check_msg(self):  # -> Coroutine
        """
        MQTTメッセージを定期的にチェックする非同期コルーチン。

        50msごとにMQTTメッセージをチェックし、受信したメッセージを処理します。
        """
        while True:
            await sleep_ms(50) # 50ms

            self._mqtt_client.check_msg()

    async def _ping(self):  # -> Coroutine
        """
        定期的にMQTTハートビートを送信する非同期コルーチン。

        _heartbeat_interval秒ごとにpingを送信して接続を維持します。
        """
        while True:
            await sleep_ms(self._heartbeat_interval * 1000) # _heartbeat_interval seconds

            self._mqtt_client.ping()

    async def _start_routines(self): # -> Coroutine
        """
        すべての非同期ルーチンを開始する非同期コルーチン。

        時刻表示、NTP再同期、MQTTメッセージチェック、pingの
        各タスクを作成し、イベントループを永続的に実行します。
        """
        def handle_exception(loop: Loop, context: dict) -> None:
            print(f"loop error! reason: {context['exception']}")
            raise Exception("loop error")

        loop: Loop = get_event_loop()
        loop.set_exception_handler(handle_exception)
        loop.create_task(self._led.routine())
        loop.create_task(self._check_and_reconnect_wifi())
        loop.create_task(self._check_msg())
        loop.create_task(self._ping())
        loop.run_forever()


if __name__ == "__main__":
    IoTLight().execute()
