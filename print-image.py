# main.py
import asyncio
from printer import SeznikPrinter

printer = SeznikPrinter()

async def main():
    # Print from file path
    await printer.print("ticket.jpg")