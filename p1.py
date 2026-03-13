
import mysql.connector
from datetime import date, timedelta

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",        # XAMPP default
        database="flight_db" # your database name
        )


def ViewAllFlights():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM flights"
        cursor.execute(query)
        flights = cursor.fetchall()

        if not flights:
            print("\n No flights available.")
            return

        print("\n========== AVAILABLE FLIGHTS ==========")
        print(f"{'Flight No':<10} {'From':<12} {'To':<12} {'Dep':<8} {'Arr':<8} {'Price':<8} {'Seats':<6}")
        print("-" * 70)

        for f in flights:
            print(f"{f[0]:<10} {f[1]:<12} {f[2]:<12} {f[3]:<8} {f[4]:<8} {f[5]:<8} {f[6]:<6}")

        print("======================================")

    except mysql.connector.Error as e:
        print(" Database Error:", e)

    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def SearchFlight():
    conn = get_db_connection()
    cursor = conn.cursor()

    source = input("From: ")
    destination = input("To  : ")

    cursor.execute(
        "SELECT * FROM flights WHERE source=%s AND destination=%s",
        (source, destination)
    )

    flights = cursor.fetchall()

    if not flights:
        print("No flights found")
    else:
        print("\n====== FLIGHT DETAILS ======")
        for f in flights:
            print(f"Flight No   : {f[0]}")
            print(f"From        : {f[1]}")
            print(f"To          : {f[2]}")
            print(f"Departure  : {f[3]}")
            print(f"Arrival    : {f[4]}")
            print(f"Price (₹)  : {f[5]}")
            print(f"Seats Left : {f[6]}")
            print("----------------------------")

    conn.close()


def CheckSeatAvailability():
    conn = get_db_connection()
    cursor = conn.cursor()

    flight_no = input("Enter Flight Number: ")

    cursor.execute(
        "SELECT seats FROM flights WHERE flight_no=%s",
        (flight_no,)
    )

    result = cursor.fetchone()

    if result is None:
        print("Flight not found")
    else:
        print("Seats Available:", result[0])

    conn.close()


def validate_phone(phone):
    return phone.isdigit() and len(phone) == 10 and phone[0] in "6789"


def validate_email(email):
    return "@" in email and "." in email



def BookingMenu():
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)   # ✅ FIX 1
    print("\n====== BOOK TICKET ======")

    # EMAIL & PHONE
    email = input("Enter Email ID: ")
    if not validate_email(email):
        print("Invalid Email")
        return

    phone = input("Enter Phone Number: ")
    if not validate_phone(phone):
        print("Invalid Phone Number")
        return

    # FROM / TO
    from_city = input("From: ").title()
    to_city = input("To  : ").title()

    cursor.execute(
        "SELECT * FROM flights WHERE source=%s AND destination=%s LIMIT 1", 
        (from_city, to_city)
    )
    flight = cursor.fetchone()

    if not flight:
        print("No flight found")
        return

    if flight[6] <= 0:
        print("No seats available")
        return

    print("Flight Found:", flight[0])
    print("Seats Available:", flight[6])

    # TRAVEL DATE
    travel_date_input = input("Enter Travel Date (YYYY-MM-DD): ")
    try:
        y, m, d = map(int, travel_date_input.split("-"))
        travel_date = date(y, m, d)
    except:
        print("Invalid date format")
        return

    today = date.today()
    if travel_date < today or travel_date > today + timedelta(days=90):
        print("Invalid travel date")
        return

    # PASSENGERS
    try:
        passengers_count = int(input("Number of Passengers: "))
    except ValueError:
        print("Invalid passenger count")
        return

    if passengers_count > flight[6]:
        print("Not enough seats")
        return

    # SAVE BOOKING ✅ FIXED QUERY
    cursor.execute(
        "INSERT INTO bookings (email, phone, flight_no, from_city, to_city, travel_date, passengers) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (email, phone, flight[0], from_city, to_city, travel_date, passengers_count)
    )
    conn.commit()
    booking_id = cursor.lastrowid

    total_cost = 0
    ticket_price = flight[5]

    # PASSENGER DETAILS
    for i in range(1, passengers_count + 1):
        print(f"\nPassenger {i}")
        name = input("Name   : ")

        try:
            age = int(input("Age    : "))
        except ValueError:
            print("Invalid Age")
            return

        gender = input("Gender : ")
        seat_pref = input("Seat Preference (Window/Aisle): ")

        print("Luggage Options")
        print("1. Hand Bag (₹2000)")
        print("2. Big Luggage (₹4000)")
        print("3. Both (₹5000)")
        lug = input("Choose option: ")

        if lug == "1":
            luggage = "Hand Bag"
            luggage_cost = 2000
        elif lug == "2":
            luggage = "Big Luggage"
            luggage_cost = 4000
        else:
            luggage = "Both"
            luggage_cost = 5000

        total_cost += ticket_price + luggage_cost

        cursor.execute(
            "INSERT INTO passengers (booking_id, name, age, gender, seat_pref, luggage) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (booking_id, name, age, gender, seat_pref, luggage)
        )

    # PAYMENT
    print("\nPayment Method")
    print("1. UPI")
    print("2. Credit Card")
    print("3. Debit Card")
    pay = input("Choose: ")

    if pay == "1":
        payment_method = "UPI"
        input("Enter UPI ID: ")
        print("UPI Payment Successful")
    else:
        card_no = input("Card Number (16 digits): ")
        cvv = input("CVV (3 digits): ")

        if not card_no.isdigit() or len(card_no) != 16 or not cvv.isdigit() or len(cvv) != 3:
            print("Invalid Card Details")
            return

        payment_method = "Card"
        print("Card Payment Successful")

    # UPDATE BOOKING & FLIGHT
    cursor.execute(
        "UPDATE bookings SET payment_method=%s, total_cost=%s WHERE booking_id=%s",
        (payment_method, total_cost, booking_id)
    )

    cursor.execute(
        "UPDATE flights SET seats = seats - %s WHERE flight_no = %s",
        (passengers_count, flight[0])
    )

    conn.commit()

    print("\nTOTAL COST: ₹", total_cost)
    print("BOOKING CONFIRMED")
    print("Booking ID :", booking_id)
    print("Flight No  :", flight[0])

    conn.close()




def ViewBookingDetails():
    conn = get_db_connection()
    cursor = conn.cursor()

    booking_id = input("Enter Booking ID: ")

    # Fetch booking info
    cursor.execute("SELECT * FROM bookings WHERE booking_id=%s", (booking_id,))
    booking = cursor.fetchone()

    if not booking:
        print(" Booking not found")
        conn.close()
        return

    # Display booking info
    print("\n====== BOOKING DETAILS ======")
    print("Booking ID    :", booking[0])
    print("Email         :", booking[1])
    print("Phone         :", booking[2])
    print("Flight No     :", booking[3])
    print("From          :", booking[4])
    print("To            :", booking[5])
    print("Travel Date   :", booking[6])
    print("Passengers    :", booking[7])
    print("Payment Method:", booking[8])
    print("Total Cost    : ₹", booking[9])

    # Fetch passenger info
    cursor.execute("SELECT name, age, gender, seat_pref, luggage FROM passengers WHERE booking_id=%s", (booking_id,))
    passengers = cursor.fetchall()

    if passengers:
        print("\n------ PASSENGER DETAILS ------")
        for i, p in enumerate(passengers, start=1):
            print(f"\nPassenger {i}:")
            print("Name       :", p[0])
            print("Age        :", p[1])
            print("Gender     :", p[2])
            print("Seat Pref  :", p[3])
            print("Luggage    :", p[4])
    else:
        print("No passengers found for this booking")

    conn.close()


def CancelBooking():
    conn = get_db_connection()
    cursor = conn.cursor()

    passenger_id = input("Enter Passenger ID to delete: ")

    # Check if passenger exists
    cursor.execute("SELECT booking_id FROM passengers WHERE id=%s", (passenger_id,))
    passenger = cursor.fetchone()

    if not passenger:
        print("Passenger ID not found")
        conn.close()
        return

    booking_id = passenger[0]

    # Delete only that passenger
    cursor.execute("DELETE FROM passengers WHERE id=%s", (passenger_id,))

    # Check remaining passengers in same booking
    cursor.execute("SELECT COUNT(*) FROM passengers WHERE booking_id=%s", (booking_id,))
    remaining = cursor.fetchone()[0]

    # If no passenger left → delete booking
    if remaining == 0:
        cursor.execute("DELETE FROM bookings WHERE booking_id=%s", (booking_id,))
        print("Last passenger deleted. Booking also removed.")

    conn.commit()
    conn.close()

    print(f"Passenger {passenger_id} deleted successfully")


def UpdateDetails():
    conn = get_db_connection()
    cursor = conn.cursor()

    booking_id = input("Enter Booking ID to update travel date: ")

    # Check if booking exists
    cursor.execute("SELECT * FROM bookings WHERE booking_id=%s", (booking_id,))
    booking = cursor.fetchone()

    if not booking:
        print(" Booking ID not found")
        conn.close()
        return

    # Input new travel date
    travel_date_input = input("Enter new Travel Date (YYYY-MM-DD): ")
    try:
        y, m, d = map(int, travel_date_input.split("-"))
        new_date = date(y, m, d)
    except:
        print(" Invalid date format")
        conn.close()
        return

    # Validate date
    today = date.today()
    if new_date < today or new_date > today + timedelta(days=90):
        print(" Travel date must be within next 3 months and not in the past")
        conn.close()
        return

    # Update travel date in database
    cursor.execute(
        "UPDATE bookings SET travel_date=%s WHERE booking_id=%s",
        (new_date, booking_id)
    )
    conn.commit()
    conn.close()

    print(f" Travel date updated successfully to {new_date} for Booking ID {booking_id}")


def DownloadTicket():
    conn = get_db_connection()
    cursor = conn.cursor()

    booking_id = input("Enter Booking ID to download ticket: ")

    #  Fetch booking info
    cursor.execute("SELECT * FROM bookings WHERE booking_id=%s", (booking_id,))
    booking = cursor.fetchone()

    if not booking:
        print(" Booking ID not found")
        conn.close()
        return

    #  Fetch passenger info
    cursor.execute(
        "SELECT name, age, gender, seat_pref, luggage FROM passengers WHERE booking_id=%s",
        (booking_id,)
    )
    passengers = cursor.fetchall()

    if not passengers:
        print(" No passengers found for this booking")
        conn.close()
        return

    #  Print Ticket Header
    print("\n====== FLIGHT TICKET ======")
    print("Booking ID  :", booking[0])
    print("Email       :", booking[1])
    print("Phone       :", booking[2])
    print("Flight No   :", booking[3])
    print("From        :", booking[4])
    print("To          :", booking[5])
    print("Travel Date :", booking[6])
    print("Payment     :", booking[8])
    print("Total Cost  : ₹", booking[9])
    print("-"*40)

    #  Print passenger details
    for i, p in enumerate(passengers, start=1):
        print(f"Passenger {i}:")
        print("Name       :", p[0])
        print("Age        :", p[1])
        print("Gender     :", p[2])
        print("Seat Type  :", p[3])
        print("Luggage    :", p[4])
        print("-"*40)

    conn.close()


def AdminLogin():
    attempts = 3

    while attempts > 0:
        email = input("\nEnter Admin Email: ")
        password = input("Enter Password: ")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM admin WHERE email=%s AND password=%s",
            (email, password)
        )

        admin = cursor.fetchone()
        conn.close()

        if admin:
            print("\n Login Successful")
            AdminMenu()
            return
        else:
            attempts -= 1
            print(f" Invalid credentials. Attempts left: {attempts}")

    print("\n Access Denied! Too many failed attempts.")


def AdminMenu():
    while True:
        print("\n====== ADMIN MENU ======")
        print("1. Add New Flight")
        print("2. Remove Flight")
        print("3. Logout")

        choice = input("Enter choice: ")

        if choice == "1":
            AddFlight()
        elif choice == "2":
            RemoveFlight()
        elif choice == "3":
            print(" Logged out successfully.")
            break
        else:
            print(" Invalid choice")


def AddFlight():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        print("\n====== ADD NEW FLIGHT ======")

        flight_no = input("Flight Number: ").strip()
        source = input("From City    : ").strip().title()
        destination = input("To City      : ").strip().title()
        departure = input("Departure    : ").strip()
        arrival = input("Arrival      : ").strip()

        price = input("Ticket Price : ").strip()
        seats = input("Total Seats  : ").strip()

        if not price.isdigit() or not seats.isdigit():
            print(" Price and Seats must be numbers")
            return

        cursor.execute(
            "INSERT INTO flights (flight_no, source, destination, departure, arrival, price, seats) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (flight_no, source, destination, departure, arrival, int(price), int(seats))
        )

        conn.commit()
        print(" Flight added successfully")

    except mysql.connector.Error as e:
        print(" Database Error:", e)

    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def RemoveFlight():
    conn = get_db_connection()
    cursor = conn.cursor()

    flight_no = input("Enter Flight No to remove: ")

    cursor.execute("SELECT * FROM flights WHERE flight_no=%s", (flight_no,))
    flight = cursor.fetchone()

    if not flight:
        print(" Flight not found")
    else:
        cursor.execute("DELETE FROM flights WHERE flight_no=%s", (flight_no,))
        conn.commit()
        print(" Flight removed successfully")

    conn.close()


def main():
    while True:
        print("""
====== INTERNATIONAL FLIGHT BOOKING (INR) ======
1. View All Flights
2. Search Flight
3. Check Seat Availability
4. Book Ticket
5. View Booking Details
6. Cancel Booking
7. Update Details
8. Download Ticket
9. Admin Login
10. Exit""")
        choice = input("Enter choice: ")

        if choice == "1":
            ViewAllFlights()
        elif choice == "2":
            SearchFlight()
        elif choice == "3":
            CheckSeatAvailability()
        elif choice == "4":
            BookingMenu()
        elif choice == "5":
            ViewBookingDetails()
        elif choice == "6":
            CancelBooking()
        elif choice == "7":
            UpdateDetails()
        elif choice == "8":
             DownloadTicket()
            
        elif choice == "9":
            AdminLogin()
        elif choice == "10":
            print("Thank you for booking international flights!")
            break
        else:
            print("Invalid choice")

# ---------------- RUN PROGRAM ----------------
main()