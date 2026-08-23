# Project Folder Structure

```
hrms_backend/
├── manage.py
├── requirements.txt
├── .env.example
├── pytest.ini
├── README.md
├── hrms/                    # project settings, root urls, wsgi/asgi
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── core/                    # shared base classes used by every module
│   ├── pagination.py
│   ├── permissions.py
│   ├── exceptions.py
│   ├── response.py
│   ├── mixins.py
│   ├── validators.py
│   └── services.py
├── apps/
│   ├── authentication/      # custom User model, JWT login/register
│   ├── employees/         # models, serializers, views, urls, admin, tests
│   ├── departments/       # models, serializers, views, urls, admin, tests
│   ├── attendance/        # models, serializers, views, urls, admin, tests
│   ├── leave/             # models, serializers, views, urls, admin, tests
│   ├── payroll/           # models, serializers, views, urls, admin, tests
│   ├── recruitment/       # models, serializers, views, urls, admin, tests
│   ├── documents/         # models, serializers, views, urls, admin, tests
│   ├── performance/       # models, serializers, views, urls, admin, tests
│   ├── assets/            # models, serializers, views, urls, admin, tests
│   ├── projects/          # models, serializers, views, urls, admin, tests
│   ├── notifications/     # models, serializers, views, urls, admin, tests
│   ├── dashboard/           # analytics aggregation endpoints
│   └── reports/             # CSV / Excel / PDF export services
├── docs/                    # this documentation set
└── postman/                 # Postman collection for manual/API testing
```

Every module app follows the identical internal layout (`models.py`, `serializers.py`,
`views.py`, `urls.py`, `admin.py`, `tests.py`) so any contributor can predict where
logic for a given feature lives.
