from turtle import Turtle, forward, left, right

file = open("kasud.txt", encoding= "utf-8")

cube_count = int(input("Enter the number of cubes: "))

for n in range(cube_count):
    for i in range(4):
        turtle = Turtle()
        turtle.forward(100)
        turtle.right(90)
        forward(100)
        left(90)
        n+=1
        right(45)
        forward(50)

file.close()
