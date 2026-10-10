from django.contrib.auth.models import User
from faculty.models import Faculty

for f in Faculty.objects.filter(user__isnull=True):
    username = f.faculty_id

    if User.objects.filter(username=username).exists():
        print(f"SKIPPED (username taken): {f.first_name} {f.last_name} -> {username}")
        continue

    u = User.objects.create_user(
        username=username,
        email=f.email,
        password=f.faculty_id
    )
    f.user = u
    f.save()
    print(f"Linked: {f.first_name} {f.last_name} -> username={username}")

print("Done.")