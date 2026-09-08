from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('datasets', '0002_alter_datasetschema_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='datarecord',
            name='fiscal_year',
            field=models.PositiveIntegerField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name='datarecord',
            name='quarter',
            field=models.PositiveSmallIntegerField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name='datarecord',
            name='period_type',
            field=models.CharField(
                max_length=10,
                choices=[('yearly', 'Yearly'), ('quarterly', 'Quarterly')],
                default='yearly',
            ),
        ),
        migrations.AddField(
            model_name='datarecord',
            name='period_label',
            field=models.CharField(max_length=20, blank=True, default=''),
        ),
    ]