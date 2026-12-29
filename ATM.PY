
balance = 10000
correct_pin = "1234"

print("===== WELCOME TO ATM =====")

pin = input("Enter your ATM PIN: ")

if pin == correct_pin:
    while True:
        print("\n===== ATM MENU =====")
        print("1. Check Balance")
        print("2. Deposit Money")
        print("3. Withdraw Money")
        print("4. Exit")

        choice = input("Enter your choice: ")

        if choice == "1":
            print("Your Balance: Rs.", balance)

        elif choice == "2":
            amount = float(input("Enter deposit amount: "))

            if amount > 0:
                balance += amount
                print("Amount deposited successfully!")
                print("Updated Balance: Rs.", balance)
            else:
                print("Enter a valid amount.")

        elif choice == "3":
            amount = float(input("Enter withdrawal amount: "))

            if amount <= 0:
                print("Enter a valid amount.")

            elif amount <= balance:
                balance -= amount
                print("Please collect your cash.")
                print("Remaining Balance: Rs.", balance)

            else:
                print("Insufficient balance.")

        elif choice == "4":
            print("Thank you for using our ATM!")
            break

        else:
            print("Invalid choice. Please try again.")

else:
    print("Incorrect PIN. Access denied.")
