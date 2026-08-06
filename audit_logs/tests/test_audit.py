def test_create_audit_log(self):

    log = AuditLog.objects.create(

        user=self.user,

        action="CREATE",

        model_name="Employee",




        

        description="Created employee"

    )


    self.assertEqual(
        log.action,
        "CREATE"
    )