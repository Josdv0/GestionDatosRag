from django.db import models
from django.core.validators import RegexValidator


class Person(models.Model):
    class DocumentType(models.TextChoices):
        CC = 'CC', 'Cédula'
        TI = 'TI', 'Tarjeta de identidad'

    class Gender(models.TextChoices):
        FEMALE = 'FEMALE', 'Femenino'
        MALE = 'MALE', 'Masculino'
        NO_BINARY = 'NO_BINARY', 'No binario'
        PREFER_NOT = 'PREFER_NOT', 'Prefiero no reportar'

    document_type = models.CharField(
        'tipo de documento',
        max_length=20,
        choices=DocumentType.choices,
    )
    document_number = models.CharField(
        'nro. documento',
        max_length=10,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[0-9]+$',
                message='El número de documento debe contener solo números.',
            )
        ],
    )
    first_name = models.CharField(
        'primer nombre',
        max_length=30,
        validators=[
            RegexValidator(
                regex=r'^[^\d]+$',
                message='El primer nombre no puede contener números.',
            )
        ],
    )
    second_name = models.CharField(
        'segundo nombre',
        max_length=30,
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^[^\d]*$',
                message='El segundo nombre no puede contener números.',
            )
        ],
    )
    last_names = models.CharField(
        'apellidos',
        max_length=60,
        validators=[
            RegexValidator(
                regex=r'^[^\d]+$',
                message='Los apellidos no pueden contener números.',
            )
        ],
    )
    birth_date = models.DateField('fecha de nacimiento')
    gender = models.CharField(
        'género',
        max_length=20,
        choices=Gender.choices,
    )
    email = models.EmailField('correo electrónico', max_length=120)
    mobile = models.CharField(
        'celular',
        max_length=16,
        validators=[
            RegexValidator(
                regex=r'^[0-9]+$',
                message='El celular debe contener solo números.',
            )
        ],
    )
    photo = models.ImageField(
        'foto',
        upload_to='photos/',
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField('creado', auto_now_add=True)
    updated_at = models.DateTimeField('actualizado', auto_now=True)

    class Meta:
        ordering = ('first_name', 'last_names')
        verbose_name = 'persona'
        verbose_name_plural = 'personas'

    def __str__(self):
        return f'{self.full_name} ({self.document_number})'

    @property
    def full_name(self):
        names = (self.first_name, self.second_name, self.last_names)
        return ' '.join(name.strip() for name in names if name.strip())


class ActivityLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'CREATE', 'Crear'
        UPDATE = 'UPDATE', 'Modificar'
        DELETE = 'DELETE', 'Borrar'
        NATURAL_QUERY = 'NATURAL_QUERY', 'Consulta natural'

    action = models.CharField(max_length=20, choices=Action.choices)
    details = models.TextField()
    document_type = models.CharField(
        'tipo de documento',
        max_length=20,
        choices=Person.DocumentType.choices,
        blank=True,
    )
    document_number = models.CharField(
        'nro. documento',
        max_length=10,
        blank=True,
    )
    question = models.TextField('pregunta', blank=True)
    response = models.TextField('respuesta', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'registro de actividad'
        verbose_name_plural = 'registro de actividad'

    def __str__(self):
        return f'{self.get_action_display()} - {self.created_at:%Y-%m-%d %H:%M}'
