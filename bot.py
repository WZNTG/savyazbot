import requests
import time
import json
import os

TOKEN = "8536758786:AAFEpiC8TIYW10ACbCs5OYKi2AbhyGOZfEQ"
OWNER_ID = 5394084759
API = f"https://api.telegram.org/bot{TOKEN}"

# Хранит: id сообщения владельцу -> chat_id отправителя
MAP_FILE = "msg_map.json"

def load_map():
    if os.path.exists(MAP_FILE):
        with open(MAP_FILE) as f:
            return json.load(f)
    return {}

def save_map(m):
    with open(MAP_FILE, "w") as f:
        json.dump(m, f)

def send(chat_id, text, reply_to=None):
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    if reply_to:
        payload["reply_to_message_id"] = reply_to
    r = requests.post(f"{API}/sendMessage", json=payload)
    return r.json()

def run():
    print("Бот запущен! Отвечай через reply на сообщения.")
    msg_map = load_map()
    offset = None

    while True:
        try:
            params = {"timeout": 30, "offset": offset}
            resp = requests.get(f"{API}/getUpdates", params=params, timeout=35)
            data = resp.json()

            for update in data.get("result", []):
                offset = update["update_id"] + 1
                msg = update.get("message")
                if not msg:
                    continue

                chat_id = msg["chat"]["id"]
                text = msg.get("text", "")

                # --- Владелец отвечает ---
                if chat_id == OWNER_ID:
                    reply = msg.get("reply_to_message")
                    if reply and text:
                        fwd_msg_id = str(reply["message_id"])
                        target_id = msg_map.get(fwd_msg_id)
                        if target_id:
                            send(int(target_id), f"💬 {text}")
                            print(f"Ответ отправлен → {target_id}")
                        else:
                            send(OWNER_ID, "⚠️ Не могу найти получателя. Сообщение устарело.")
                    elif not reply:
                        send(OWNER_ID, "ℹ️ Чтобы ответить — нажми <b>Reply</b> на нужное сообщение.")
                    continue

                # --- Входящее от пользователя ---
                if not text:
                    send(chat_id, "Принимаю только текстовые сообщения.")
                    continue

                user = msg["from"]
                name = user.get("first_name", "Неизвестно")
                username = user.get("username", "")

                header = f"✉️ <b>{name}</b>"
                if username:
                    header += f" (@{username})"
                header += f"\n🆔 <code>{chat_id}</code>\n\n{text}"

                result = send(OWNER_ID, header)

                # Сохраняем маппинг: id пересланного сообщения -> chat_id отправителя
                if result.get("ok"):
                    fwd_id = str(result["result"]["message_id"])
                    msg_map[fwd_id] = str(chat_id)
                    if len(msg_map) > 1000:
                        keys = list(msg_map.keys())
                        for k in keys[:200]:
                            del msg_map[k]
                    save_map(msg_map)

                send(chat_id, "✅ Сообщение доставлено!")

        except Exception as e:
            print(f"Ошибка: {e}")
            time.sleep(5)

if __name__ == "__main__":
    run()
