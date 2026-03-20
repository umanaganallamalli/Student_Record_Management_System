from student_operations import *
while True:
    print("---------------------------------")
    print("\n---Student Management System---")
    print("---------------------------------")
    print("1.Add Student")
    print("2.view students")
    print("3.search student")
    print("4.Update marks")
    print("5.delete student ")   
    print("6.exit")
    print("---------------------------------")
    choice=input("Enter your choice")
    if choice == "1":
        add_student()
    elif choice == "2":
        view_student()
    elif choice == "3":
        search_student() 
    elif choice == "4":
        update_marks()
    elif choice == "5":
        delete_student()
    elif choice == "6":
        print("exit")
        break
    else:
        print("Invalid choice")