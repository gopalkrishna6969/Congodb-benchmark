import gzip

file_path = "data/ca-HepPh.txt.gz"

with gzip.open(file_path, "rt") as file:
    for i in range(20):
        line = file.readline()

        if not line:
            break

        print(line.rstrip())