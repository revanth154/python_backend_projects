from django.db import transaction


class DocumentService:

    @staticmethod
    @transaction.atomic
    def upload_document(serializer):

        return serializer.save()

    @staticmethod
    @transaction.atomic
    def update_document(serializer):

        return serializer.save()

    @staticmethod
    @transaction.atomic
    def delete_document(instance):

        instance.delete()