from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    full_name = models.CharField("ФИО", max_length=255, blank=True)
    phone = models.CharField("Телефон", max_length=64, blank=True)
    must_change_password = models.BooleanField("Сменить пароль при входе", default=True)
    object_level_only = models.BooleanField(
        "Только объектные права (ограниченный доступ)",
        default=False,
        help_text="Если включено, пользователь видит только объекты, к которым ему выдан доступ через «Object permissions».",
    )

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def get_full_name(self):
        return self.full_name or self.username

    def get_short_name(self):
        return self.full_name or self.username

    def set_password(self, raw_password):
        super().set_password(raw_password)
        self.must_change_password = False

    def __str__(self):
        return self.get_full_name()


class Department(models.Model):
    name = models.CharField("Название", max_length=200, unique=True)
    head = models.ForeignKey(
        "accounts.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="headed_departments",
        verbose_name="Руководитель",
    )
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        verbose_name = "Подразделение"
        verbose_name_plural = "Подразделения"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Person(models.Model):
    full_name = models.CharField("ФИО", max_length=255)
    position = models.CharField("Должность", max_length=200, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="members",
        verbose_name="Подразделение",
    )
    email = models.EmailField("E-mail", blank=True)
    phone = models.CharField("Телефон", max_length=64, blank=True)
    is_active = models.BooleanField("Работает", default=True)
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="person",
        verbose_name="Учётная запись",
    )
    notes = models.TextField("Примечания", blank=True)

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name
