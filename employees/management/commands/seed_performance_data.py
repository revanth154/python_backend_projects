import random
import time
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from departments.models import Department
from employees.models import Employee, Skill, EmployeeProfile
from attendance.models import Attendance

User = get_user_model()

class Command(BaseCommand):
    help = 'Bulk seeds the database with 10 Departments, 5000 Employees, and 50000 Attendance logs'

    def handle(self, *args, **options):
        self.stdout.write("Starting high-performance seeding process...")
        start_time = time.time()

        # 1. Generate password hash once to bypass hashing 5000 times (which takes 10+ minutes)
        self.stdout.write("Generating password hash...")
        hashed_password = make_password("password123")

        # 2. Clear old data securely
        self.stdout.write("Clearing existing non-superuser records...")
        with transaction.atomic():
            User.objects.filter(is_superuser=False).delete()
            Employee.objects.all().delete()
            Department.objects.all().delete()

        # 3. Pools of data
        first_names = ['John', 'Jane', 'Michael', 'Emily', 'David', 'Sarah', 'James', 'Jessica', 
                       'Robert', 'Karen', 'William', 'Nancy', 'Joseph', 'Betty', 'Thomas', 
                       'Lisa', 'Charles', 'Sandra', 'Daniel', 'Donna', 'Matthew', 'Ruth', 
                       'Anthony', 'Patricia', 'Mark', 'Linda', 'Paul', 'Barbara', 'Steven', 'Elizabeth']
        
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Miller', 'Davis', 
                      'Garcia', 'Rodriguez', 'Wilson', 'Martinez', 'Anderson', 'Taylor', 
                      'Thomas', 'Hernandez', 'Moore', 'Martin', 'Jackson', 'Thompson', 'White', 
                      'Lopez', 'Lee', 'Gonzalez', 'Harris', 'Clark', 'Lewis', 'Robinson', 'Walker', 
                      'Young', 'Allen']

        dept_names = ['Engineering', 'Human Resources', 'Sales', 'Marketing', 'Customer Support',
                      'Finance', 'Legal & Compliance', 'Product Management', 
                      'Operations & Logistics', 'Quality Assurance']

        designations = ['Software Engineer', 'Senior Developer', 'UI/UX Designer', 'HR Coordinator',
                        'Sales Executive', 'Marketing Associate', 'Support Specialist', 
                        'Financial Analyst', 'Legal Counsel', 'Product Owner', 'QA Tester']

        # 4. Seed Departments
        depts = []
        for name in dept_names:
            dept = Department(name=name, description=f"The {name} department.")
            depts.append(dept)
        Department.objects.bulk_create(depts)
        depts = list(Department.objects.all())
        self.stdout.write(f"Seeded {len(depts)} departments.")

        # 5. Seed Skills
        skills = []
        for s_name in ['Python', 'Django', 'PostgreSQL', 'HTML', 'CSS', 'JS', 'React', 'Git']:
            skill, _ = Skill.objects.get_or_create(name=s_name, defaults={'description': s_name})
            skills.append(skill)

        # 6. Seed Employees, Users, Profiles in bulk
        employees_to_create = []
        users_to_create = []
        
        self.stdout.write("Preparing 5,000 employees and users...")
        for i in range(1, 5001):
            first = random.choice(first_names)
            last = random.choice(last_names)
            emp_id = f"EMP{10000 + i}"
            email = f"emp{i}@company.com"
            
            emp = Employee(
                employee_id=emp_id,
                first_name=first,
                last_name=last,
                email=email,
                phone=f"+15551{i:05d}",
                salary=random.randint(1000000, 5600000),
                joining_date=date.today() - timedelta(days=random.randint(0, 1000)),
                designation=random.choice(designations),
                department=random.choice(depts),
                status=random.choice(['active', 'active', 'active', 'inactive']) # mostly active
            )
            employees_to_create.append(emp)

            user = User(
                email=email,
                password=hashed_password,
                employee_id=emp_id,
                first_name=first,
                last_name=last,
                role='EMPLOYEE',
                is_active=(emp.status == 'active'),
                phone=emp.phone
            )
            users_to_create.append(user)

        self.stdout.write("Bulk creating 5,000 Employees...")
        Employee.objects.bulk_create(employees_to_create)
        
        # Pull generated employee objects from database
        all_employees = list(Employee.objects.all().order_by('id'))
        
        # Link user records to created employee_id codes
        self.stdout.write("Bulk creating 5,000 User accounts...")
        User.objects.bulk_create(users_to_create)
        
        # Seed Employee Profiles
        profiles_to_create = []
        for emp in all_employees:
            profile = EmployeeProfile(
                employee=emp,
                address=f"Street Address {random.randint(1, 1000)}",
                birth_date=date.today() - timedelta(days=365 * random.randint(22, 55)),
                emergency_contact=f"+15559{random.randint(10000, 99999)}",
                blood_group=random.choice(['A+', 'B+', 'O+', 'AB+']),
                bio=f"Bio of employee {emp.employee_id}"
            )
            profiles_to_create.append(profile)
            
        self.stdout.write("Bulk creating 5,000 Employee Profiles...")
        EmployeeProfile.objects.bulk_create(profiles_to_create)

        # 7. Seed Attendance records (10 per employee = 50,000 total records)
        self.stdout.write("Preparing 50,000 attendance records...")
        attendance_to_create = []
        statuses = ['present', 'present', 'present', 'absent', 'leave']
        
        # Use last 15 days for attendance logs
        target_dates = [date.today() - timedelta(days=d) for d in range(1, 16)]
        
        for emp in all_employees:
            chosen_dates = random.sample(target_dates, k=10)
            for d in chosen_dates:
                att = Attendance(
                    employee=emp,
                    date=d,
                    status=random.choice(statuses)
                )
                attendance_to_create.append(att)

        self.stdout.write("Bulk creating 50,000 Attendance records (in chunks of 10,000)...")
        Attendance.objects.bulk_create(attendance_to_create, batch_size=10000)

        elapsed = time.time() - start_time
        self.stdout.write(self.style.SUCCESS(
            f"Successfully seeded database in {elapsed:.2f} seconds!\n"
            f"Summary:\n"
            f"  - Departments: 10\n"
            f"  - Employees: 5,000\n"
            f"  - Attendance Records: 50,000"
        ))
