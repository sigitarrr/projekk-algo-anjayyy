
import csv_handler as db
import admin_menu
import customer_menu

import questionary
import pyfiglet
from colorama import Fore, Style, init

init(autoreset=True)

def main():
    db.init_data()

    while True:
        db.expire_pending()
        judul = pyfiglet.figlet_format("BARBERSHOP'S")
        print(Fore.CYAN + judul)

        print(Fore.YELLOW + "=" * 55)
        print(Fore.GREEN + "           SISTEM MANAJEMEN & RESERVASI")
        print(Fore.YELLOW + "=" * 55)

        pil = questionary.select(
            "Silakan pilih menu:",
            choices=[
                "1. Login Admin",
                "2. Menu Pelanggan",
                "3. Keluar"
            ],
            pointer="➤",
            style=questionary.Style([
                ("question", "fg:cyan bold"),
                ("pointer", "fg:yellow bold"),
                ("selected", "fg:green bold"),
                ("highlighted", "fg:cyan bold")
            ])
        ).ask()

        if pil is None:
            break

        elif pil == "1. Login Admin":
            admin = admin_menu.login()

            if admin:
                admin_menu.dashboard(admin)

        elif pil == "2. Menu Pelanggan":
            customer_menu.menu_pelanggan()

        elif pil == "3. Keluar":
            if db.yakin("Yakin ingin keluar?"):
                db.simpan_semua()
                print(Fore.GREEN + "\nSeluruh data CSV tersimpan.")
                print(Fore.CYAN + "Terima kasih telah menggunakan Barbershop!")
                break


if __name__ == "__main__":
    try:
        main()

    except (KeyboardInterrupt, EOFError):
        db.simpan_semua()
        print(Fore.YELLOW + "\nProgram dihentikan. Data tersimpan.")
