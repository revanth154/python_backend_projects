import random
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import get_user_model
from departments.models import Department
from employees.models import Employee, Skill

User = get_user_model()

class Command(BaseCommand):
    help = 'Seed the database with 10 Departments, 20 Managers, and 100 Employees'

    def handle(self, *args, **options):
        self.stdout.write("Starting data seeding process...")

        # Sample pool arrays
        first_names = [
            'John', 'Jane', 'Michael', 'Emily', 'David', 'Sarah', 'James', 'Jessica', 
            'Robert', 'Karen', 'William', 'Nancy', 'Joseph', 'Betty', 'Thomas', 
            'Lisa', 'Charles', 'Sandra', 'Daniel', 'Donna', 'Matthew', 'Ruth', 
            'Anthony', 'Patricia', 'Mark', 'Linda', 'Paul', 'Barbara', 'Steven', 'Elizabeth'
        ]
        last_names = [
            'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Miller', 'Davis', 
            'Garcia', 'Rodriguez', 'Wilson', 'Martinez', 'Anderson', 'Taylor', 
            'Thomas', 'Hernandez', 'Moore', 'Martin', 'Jackson', 'Thompson', 'White', 
            'Lopez', 'Lee', 'Gonzalez', 'Harris', 'Clark', 'Lewis', 'Robinson', 'Walker', 
            'Young', 'Allen'
        ]
        
        dept_names = [
            'Engineering', 'Human Resources', 'Sales', 'Marketing', 'Customer Support',
            'Finance & Payroll', 'Legal & Compliance', 'Product Management', 
            'Operations & Logistics', 'Quality Assurance'
        ]

        designations = [
            'Software Engineer', 'Senior Developer', 'UI/UX Designer', 'HR Coordinator',
            'Sales Executive', 'Marketing Associate', 'Support Specialist', 
            'Financial Analyst', 'Legal Counsel', 'Product Owner', 'QA Tester'
        ]

        skills_list = [
            'Python', 'Django', 'PostgreSQL', 'HTML', 'CSS', 'JavaScript', 
            'React', 'Git', 'Excel', 'Public Speaking', 'Customer Service',
            'Negotiation', 'Recruiting', 'Accounting', 'Project Management'
        ]

        with transaction.atomic():
            # 0. Create Skills
            skills_objs = []
            for skill_name in skills_list:
                skill, _ = Skill.objects.get_or_create(
                    name=skill_name,
                    defaults={'description': f'Skill: {skill_name}'}
                )
                skills_objs.append(skill)

            # 1. Create 10 Departments
            departments = []
            for name in dept_names:
                dept, created = Department.objects.get_or_create(
                    name=name,
                    defaults={'description': f'The corporate {name} department.'}
                )
                departments.append(dept)
            self.stdout.write(self.style.SUCCESS(f"Seeded {len(departments)} departments."))

            # 2. Create 20 Managers
            managers_created = 0
            for i in range(20):
                first = random.choice(first_names)
                last = random.choice(last_names)
                emp_id = f"MGR{1000 + i}"
                email = f"{first.lower()}.{last.lower()}{i}@company.com"
                
                # Check user existence
                if not User.objects.filter(employee_id=emp_id).exists():
                    # Create Employee
                    emp = Employee.objects.create(
                        employee_id=emp_id,
                        first_name=first,
                        last_name=last,
                        email=email,
                        phone=f"+15550100{i:02d}",
                        salary=random.randint(3400000, 6000000),
                        joining_date=timezone.now().date() - timezone.timedelta(days=random.randint(200, 1000)),
                        designation="Department Manager",
                        department=random.choice(departments),
                        status='active'
                    )
                    emp.skills.add(*random.sample(skills_objs, k=random.randint(3, 6)))
                    
                    # Create corresponding User
                    User.objects.create_user(
                        email=email,
                        password="password123",
                        employee_id=emp_id,
                        first_name=first,
                        last_name=last,
                        role=User.MANAGER,
                        is_active=True,
                        phone=emp.phone
                    )
                    managers_created += 1

            self.stdout.write(self.style.SUCCESS(f"Seeded {managers_created} Managers (User + Employee profile)."))

            # 3. Create 100 Employees
            employees_created = 0
            for i in range(100):
                first = random.choice(first_names)
                last = random.choice(last_names)
                emp_id = f"EMP{2000 + i}"
                email = f"{first.lower()}.{last.lower()}{i}@company.com"
                
                if not User.objects.filter(employee_id=emp_id).exists():
                    # Create Employee
                    emp = Employee.objects.create(
                        employee_id=emp_id,
                        first_name=first,
                        last_name=last,
                        email=email,
                        phone=f"+15550200{i:02d}",
                        salary=random.randint(1800000, 3200000),
                        joining_date=timezone.now().date() - timezone.timedelta(days=random.randint(10, 500)),
                        designation=random.choice(designations),
                        department=random.choice(departments),
                        status='active'
                    )
                    emp.skills.add(*random.sample(skills_objs, k=random.randint(2, 5)))
                    
                    # Create corresponding User
                    User.objects.create_user(
                        email=email,
                        password="password123",
                        employee_id=emp_id,
                        first_name=first,
                        last_name=last,
                        role=User.EMPLOYEE,
                        is_active=True,
                        phone=emp.phone
                    )
                    employees_created += 1

            self.stdout.write(self.style.SUCCESS(f"Seeded {employees_created} regular Employees (User + Employee profile)."))

        self.stdout.write(self.style.SUCCESS("Database seeding completed successfully!"))
