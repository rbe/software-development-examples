def read_tasks(text):
    tasks = []
    for part in text.split(","):
        tasks = tasks.append(part.strip())
    return tasks


print(read_tasks("shelf, vet, soup"))
