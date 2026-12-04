def printNumDesc(num):
    print(num, end=" ")
    if (num > 0):
        printNumDesc(num - 1)

printNumDesc(12)