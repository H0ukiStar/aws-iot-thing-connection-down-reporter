import json

import boto3

def lambda_handler(event, context) -> None:
    client = boto3.client("iot-data")

    shadow: dict = {
        "state": {
            "reported": {
                "connected": False
            }
        }
    }

    response: dict = client.update_thing_shadow(
        thingName = event["thingName"],
        payload = json.dumps(shadow, ensure_ascii=False)
    )

    if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
        raise Exception("DeviceShadowの更新に失敗")
