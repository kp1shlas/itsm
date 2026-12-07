import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
django.setup()

from django.test import Client
from apps.accounts.models import User
from apps.inventory.models import Equipment
import re

c = Client()
c.login(username='admin', password='ChangeMe-2026')

eq = Equipment.objects.first()
print(f'Equipment: {eq.name} (pk={eq.pk})')

# First GET the delete page to see the form
r = c.get(f'/admin/inventory/equipment/{eq.pk}/delete/')
print(f'GET status: {r.status_code}')
content = r.content.decode()

# Find the form tag
form_match = re.search(r'<form[^>]*>', content)
if form_match:
    print('Form:', form_match.group()[:200])

# Find the submit button
btn_match = re.search(r'<button[^>]*type="submit"[^>]*>', content)
if btn_match:
    print('Submit button:', btn_match.group()[:200])

# Find action attribute
action_match = re.search(r'action="([^"]*)"', content)
if action_match:
    print('Form action:', action_match.group(1))

# Find all input fields
inputs = re.findall(r'<input[^>]*name="([^"]*)"[^>]*value="([^"]*)"[^>]*>', content)
print('Inputs:')
for name, val in inputs[:10]:
    print(f'  {name}: {val}')

# Find csrfmiddlewaretoken
csrf_match = re.search(r'name="csrfmiddlewaretoken" value="([^"]*)"', content)
if csrf_match:
    print(f'CSRF token found: {csrf_match.group(1)[:20]}...')

# Now try POST with the form data
print('\n--- POST delete ---')
# Extract post data from the form
post_data = {
    'csrfmiddlewaretoken': csrf_match.group(1) if csrf_match else '',
    'post': 'yes',  # Django admin expects 'post' parameter
}

# POST with the form data
r = c.post(f'/admin/inventory/equipment/{eq.pk}/delete/', post_data)
print(f'POST status: {r.status_code}')
if r.status_code == 302:
    print(f'Redirect: {r.get("Location", "N/A")}')
    # Check if deleted
    if not Equipment.objects.filter(pk=eq.pk).exists():
        print('SUCCESS: Item was deleted!')
    else:
        print('Item still exists')
elif r.status_code == 200:
    print('POST returned 200 - checking content')
    content2 = r.content.decode()
    if 'deleted' in content2.lower() or 'успешно' in content2.lower():
        print('Success message found')
    else:
        print('Response preview:', content2[:500])