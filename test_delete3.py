import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.inventory.models import Equipment
import re

c = Client()
c.login(username='admin', password='ChangeMe-2026')

# Test equipment delete with proper form data
eq = Equipment.objects.first()
print(f'Equipment: {eq.name} (pk={eq.pk})')
print(f'Before delete count: {Equipment.objects.count()}')

# GET delete page
r = c.get(f'/admin/inventory/equipment/{eq.pk}/delete/')
content = r.content.decode()

# Extract CSRF and form data
csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]*)"', content)
form_action_match = re.search(r'action="([^"]*)"', content)
method_match = re.search(r'method="([^"]*)"', content)

print(f'Form action: {form_action_match.group(1) if form_action_match else "N/A"}')
print(f'Form method: {method_match.group(1) if method_match else "N/A"}')
print(f'CSRF: {csrf_match.group(1)[:20] if csrf_match else "NOT FOUND"}...')

# Check what the delete confirmation looks like
if 'post' in content:
    print('Has "post" in content')
if 'Are you sure' in content or 'Удаление' in content or 'удалить' in content.lower():
    print('Has delete confirmation text')

# Find all hidden inputs
inputs = re.findall(r'<input[^>]*name="([^"]*)"[^>]*value="([^"]*)"[^>]*>', content)
print('Hidden inputs:')
for name, val in inputs:
    print(f'  {name}: {val}')

# POST with proper form data
post_data = {
    'csrfmiddlewaretoken': csrf_match.group(1) if csrf_match else '',
    'post': 'yes',
}

print('\n--- POST delete ---')
r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/', post_data)
print(f'POST status: {r.status_code}')
print(f'Redirect: {r.get("Location", "N/A") if r.status_code == 302 else "N/A"}')
print(f'After delete count: {Equipment.objects.count()}')

if r.status_code == 200:
    content2 = r.content.decode()
    # Check for success or error messages
    if 'deleted' in content2.lower() or 'успешно' in content2.lower() or 'success' in content2.lower():
        print('SUCCESS message found!')
    if 'error' in content2.lower() or 'ошибк' in content2.lower():
        print('ERROR message found!')
        # Show error
        if 'errornote' in content2:
            start = content2.find('errornote')
            end = content2.find('</div>', start)
            print('Error:', content2[start:end+6])