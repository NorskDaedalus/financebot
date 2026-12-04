from signalbot import Command, Context
import finance_commands
import inspect
from datetime import datetime




class SCRIBE(Command):
    async def handle(self, c: Context):
        response = None
        print(f"New Finance message: {c.message.text}")

        message = c.message.text
        timestamp = datetime.now()
        user = c.message.source
        print(f"message from {user}")
        command_word = message.split()[0]
        raw_keywords = message.replace(command_word,"",1).strip().split(";")
        command_word = command_word.lower()
        keywords = []
        for entry in raw_keywords:
            keywords.append(entry.strip())

        print(f"Parsed command for {command_word}: {keywords}.")

        if command_word == "help":
            if keywords[0] == '':
                a = inspect.getmembers(finance_commands, inspect.isfunction)
                response = f"""The keywords which SCRIBE currently supports are '{"', '".join([i[0] for i in a])}'.
For more information, query "help keyword." """
            else:
                fun = getattr(finance_commands, keywords[0])
                response = fun.__doc__
        else: response = getattr(finance_commands, command_word)(keywords, user, timestamp)     


        print(f"Final response: {response}",flush=True) 
        if response: await c.reply(response)
        