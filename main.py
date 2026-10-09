# List of enrolled courses for the student
enrolled_courses = []

def search_course():
    print("\n--- Department-wise Course Search ---")
    print("Available Departments:")
    
    # Store lower-case names to match input easily
    dept_lookup = {}
    for dept in department_catalog.keys():
        print(f" - {dept}")
        dept_lookup[dept.lower()] = dept

    user_dept = input("\nEnter the department name to view courses: ").strip()

    if user_dept.lower() in dept_lookup:
        matched_dept = dept_lookup[user_dept.lower()]
        print(f"\nCourses in {matched_dept}:")
        for c in department_catalog[matched_dept]:
            print(f"   - {c}")
    else:
        print("\nDepartment not found! Please check the department name and try again.")

def add_course():
    print("\n--- Enroll / Add Course ---")
    
    # Check if the user wants to search first using 'yes' or 'no'
    check_search = input("Would you like to search available courses first? (yes/no): ").strip().lower()
    
    if check_search == 'yes':
        print("\nRedirecting to Main Menu... Please press 1 to search courses.")
        return  # Redirect back to main menu
    elif check_search != 'no':
        print("\nInvalid input! Please enter either 'yes' or 'no'. Returning to Main Menu...")
        return

    course_name = input("\nEnter the course name you want to enroll in: ").strip()
    
    # Check if course exists in catalog
    found_in_catalog = False
    for dept, courses in department_catalog.items():
        if course_name.lower() in [c.lower() for c in courses]:
            found_in_catalog = True
            # Match original casing
            for catalog_course in courses:
                if catalog_course.lower() == course_name.lower():
                    course_name = catalog_course
            break
            
    if found_in_catalog:
        if course_name in enrolled_courses:
            print(f"You are already enrolled in '{course_name}'!")
        else:
            enrolled_courses.append(course_name)
            print(f"Successfully enrolled in '{course_name}'!")
    else:
        print("This course is not available in the catalog.")

def drop_course():
    print("\n--- Drop Course Module ---")
    if not enrolled_courses:
        print("You have not enrolled in any course yet.")
        return
        
    print("Your Enrolled Courses:", enrolled_courses)
    
    # Confirmation prompt with strict validation
    confirm = input("\nAre you sure you want to drop a course? (yes/no): ").strip().lower()
    
    if confirm == 'no':
        print("Drop course cancelled. Returning to Main Menu...")
        return
    elif confirm != 'yes':
        print("Invalid input! Please enter either 'yes' or 'no'. Returning to Main Menu...")
        return
        
    course_name = input("Enter course name you want to drop: ").strip()
    
    # Case insensitive match for dropping
    matched_course = None
    for c in enrolled_courses:
        if c.lower() == course_name.lower():
            matched_course = c
            break
            
    if matched_course:
        enrolled_courses.remove(matched_course)
        print(f"Course '{matched_course}' has been dropped successfully!")
    else:
        print("This course was not found in your enrolled list.")

def main():
    while True:
        print("\n=== Student Enrollment System ===")
        print("1. Search Courses Department-wise")
        print("2. Enroll (Add Course)")
        print("3. Drop Course")
        print("4. View Enrolled Courses")
        print("5. Exit")
        
        choice = input("Enter choice (1-5): ").strip()
        
        if choice == '1':
            search_course()
        elif choice == '2':
            add_course()
        elif choice == '3':
            drop_course()
        elif choice == '4':
            print("\nYour Enrolled Courses:", enrolled_courses if enrolled_courses else "No courses enrolled yet.")
        elif choice == '5':
            print("Exiting system. Goodbye!")
            break
        else:
            print("Invalid choice, please enter a number from 1 to 5.")

if __name__ == "__main__":
    main()