# aws-iot-thing-connection-down-reporter

AWS IoT Thing の MQTT 切断イベントを検知し、
該当の Thing の Device Shadow に接続状態をレポートする
AWS Lambda のサンプル実装です。

IoT Thing からは常に「connected: true」をレポートし、
この Lambda 関数が「connected: false」をレポートすることで、
IoT デバイスが「今オンラインか／オフラインか」を
Device Shadow 経由で簡単に把握できるようになります。

---

This is a sample AWS Lambda implementation that detects MQTT disconnection events of AWS IoT Things and reports the connection status to the Device Shadow of the corresponding Thing.

The IoT Thing always reports "connected: true", while this Lambda function reports "connected: false".
This allows you to easily determine whether an IoT device is online or offline via the Device Shadow.

## 背景 / Background

AWS IoT Core では、フリートインデックス（Fleet Indexing）を使用することで、
IoT デバイスの接続状態を取得できます。
しかし、IoT デバイスの状態（接続状態のほか、照明器具であれば「明るさ」など）を取得する場合、
フリートインデックスと Device Shadow の 2 か所にアクセスする必要が生じます。

本リポジトリのサンプルでは、Device Shadow に接続状態を保持する state を持たせておき、
MQTT 切断イベントをトリガーに Device Shadow の reported state を更新します。
これにより、接続状態を含む IoT デバイスの状態を Device Shadow に集約でき、
状態取得の複雑さを解消します。

---

AWS IoT Core allows you to obtain the connection status of IoT devices by using Fleet Indexing.
However, when retrieving the state of an IoT device
(such as connection status, or attributes like "brightness" in the case of lighting devices),
you need to access both Fleet Indexing and the Device Shadow.

The sample in this repository keeps the connection status as part of the Device Shadow state
and updates the reported state of the Device Shadow when an MQTT disconnection event occurs.
By doing so, the state of an IoT device, including its connection status,
can be consolidated into the Device Shadow, reducing the complexity of state retrieval.

## リポジトリ構成 / Repository Structure

本レポジトリは、IoT Thing 側と AWS 側の両方のサンプルコードを含んでいます。

- `lambda/`
  IoT Thing の MQTT 切断イベント（Lifecycle Events）をトリガーに、
  対象の Thing の Device Shadow に `connected: false` を報告する
  AWS Lambda（AWS SAM）のサンプルコードです。

- `micropython/`
  IoT Thing 側（MicroPython）でのサンプル実装です。
  デバイスが接続中である間、Device Shadow に `connected: true` を含む状態
  （例：brightness など）を継続的に報告する想定のコードを格納しています。

---

This repository contains sample implementations for both the IoT Thing side and the AWS side.

- `lambda/`
  A sample AWS Lambda implementation (using AWS SAM) that is triggered by MQTT disconnection
  lifecycle events and reports `connected: false` to the Device Shadow of the corresponding Thing.

- `micropython/`
  Sample implementation for the IoT Thing side using MicroPython.
  While the device is connected, it continuously reports its state (for example, `brightness`)
  along with `connected: true` to the Device Shadow.

## 関連記事 / Related Article

本リポジトリは以下の記事のサンプルコードを格納するために作成しています、
合わせて確認いただけると幸いです。

[AWS IoT Core でモノの接続状態をオンデマンドで取得する2つの方法](https://qiita.com/h0uk1st4r/items/e80c2a47766e71974de6)

---

This repository was created to store the sample code for the following article. Please check it out as well.

[AWS IoT Core でモノの接続状態をオンデマンドで取得する2つの方法](https://qiita.com/h0uk1st4r/items/e80c2a47766e71974de6)
