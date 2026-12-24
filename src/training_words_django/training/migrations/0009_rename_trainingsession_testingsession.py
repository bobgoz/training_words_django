from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('training', '0008_unique_slug_field'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.RenameModel(
                    old_name='TrainingSession',
                    new_name='TestingSession',
                ),
                migrations.AlterModelTable(
                    name='testingsession',
                    table='training_trainingsession',
                ),
            ],
        ),
    ]
