import datetime

from django.db import migrations, models


def migrate_old_person_fields(apps, schema_editor):
    Person = apps.get_model('persons', 'Person')
    for person in Person.objects.all().iterator():
        parts = person.name.split(maxsplit=1)
        person.document_type = 'CC'
        person.document_number = person.document
        person.first_name = parts[0]
        person.second_name = ''
        person.last_names = parts[1] if len(parts) > 1 else 'Sin apellido'
        person.birth_date = datetime.date(1900, 1, 1)
        person.gender = 'NOT_SPECIFIED'
        person.mobile = person.phone
        person.save(
            update_fields=[
                'document_type',
                'document_number',
                'first_name',
                'second_name',
                'last_names',
                'birth_date',
                'gender',
                'mobile',
            ]
        )


class Migration(migrations.Migration):
    dependencies = [
        ('persons', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='person',
            name='document_type',
            field=models.CharField(
                choices=[
                    ('CC', 'Cédula de ciudadanía'),
                    ('CE', 'Cédula de extranjería'),
                    ('TI', 'Tarjeta de identidad'),
                    ('PASSPORT', 'Pasaporte'),
                ],
                default='CC',
                max_length=20,
                verbose_name='tipo de documento',
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='person',
            name='document_number',
            field=models.CharField(
                max_length=30,
                null=True,
                verbose_name='nro. documento',
            ),
        ),
        migrations.AddField(
            model_name='person',
            name='first_name',
            field=models.CharField(
                max_length=50,
                null=True,
                verbose_name='primer nombre',
            ),
        ),
        migrations.AddField(
            model_name='person',
            name='second_name',
            field=models.CharField(
                blank=True,
                default='',
                max_length=50,
                verbose_name='segundo nombre',
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='person',
            name='last_names',
            field=models.CharField(
                max_length=100,
                null=True,
                verbose_name='apellidos',
            ),
        ),
        migrations.AddField(
            model_name='person',
            name='birth_date',
            field=models.DateField(
                null=True,
                verbose_name='fecha de nacimiento',
            ),
        ),
        migrations.AddField(
            model_name='person',
            name='gender',
            field=models.CharField(
                choices=[
                    ('FEMALE', 'Femenino'),
                    ('MALE', 'Masculino'),
                    ('OTHER', 'Otro'),
                    ('NOT_SPECIFIED', 'Prefiero no decir'),
                ],
                max_length=20,
                null=True,
                verbose_name='género',
            ),
        ),
        migrations.AddField(
            model_name='person',
            name='mobile',
            field=models.CharField(
                max_length=30,
                null=True,
                verbose_name='celular',
            ),
        ),
        migrations.RunPython(migrate_old_person_fields, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='person',
            name='document_number',
            field=models.CharField(
                max_length=30,
                unique=True,
                verbose_name='nro. documento',
            ),
        ),
        migrations.AlterField(
            model_name='person',
            name='first_name',
            field=models.CharField(max_length=50, verbose_name='primer nombre'),
        ),
        migrations.AlterField(
            model_name='person',
            name='last_names',
            field=models.CharField(max_length=100, verbose_name='apellidos'),
        ),
        migrations.AlterField(
            model_name='person',
            name='birth_date',
            field=models.DateField(verbose_name='fecha de nacimiento'),
        ),
        migrations.AlterField(
            model_name='person',
            name='gender',
            field=models.CharField(
                choices=[
                    ('FEMALE', 'Femenino'),
                    ('MALE', 'Masculino'),
                    ('OTHER', 'Otro'),
                    ('NOT_SPECIFIED', 'Prefiero no decir'),
                ],
                max_length=20,
                verbose_name='género',
            ),
        ),
        migrations.AlterField(
            model_name='person',
            name='mobile',
            field=models.CharField(max_length=30, verbose_name='celular'),
        ),
        migrations.RemoveField(model_name='person', name='name'),
        migrations.RemoveField(model_name='person', name='document'),
        migrations.RemoveField(model_name='person', name='phone'),
        migrations.RemoveField(model_name='person', name='city'),
        migrations.AlterModelOptions(
            name='person',
            options={
                'ordering': ('first_name', 'last_names'),
                'verbose_name': 'persona',
                'verbose_name_plural': 'personas',
            },
        ),
    ]
