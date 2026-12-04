from signalbot import SignalBot
import botscripts
import settings


url = settings.SIGNAL["service_address"]
phone = settings.SIGNAL["phone_number"]


if __name__ == "__main__":
    print(f"Starting signalbot server for {phone} at {url}")
    bot = SignalBot({"signal_service":url, "phone_number":phone})
    bot.register(botscripts.SCRIBE(),contacts=settings.SIGNAL["contacts"])#,groups=settings.SIGNAL["finance_groups"])
    bot.start()


