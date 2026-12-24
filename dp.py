from abc import ABC, abstractmethod


class ChatMediator(ABC):
    @abstractmethod
    def add_user(self, user): ...
    @abstractmethod
    def remove_user(self, user): ...
    @abstractmethod
    def block_user(self, blocker, blocked): ...
    @abstractmethod
    def broadcast(self, sender, message): ...
    @abstractmethod
    def send_private(self, sender, receiver_name, message): ...


class ChatRoom(ChatMediator):
    """Concrete Mediator: the only object that knows all the users."""

    def __init__(self, name):
        self.name = name
        self._users = {}       # name -> User
        self._blocked = set()  # (blocker, blocked) pairs

    def add_user(self, user):
        if user.name in self._users:
            print(f"  (!) The name {user.name} is already taken.")
            return
        self._users[user.name] = user
        user.mediator = self
        print(f"[{self.name}] {user.role} {user.name} joined the room.")

    def remove_user(self, user):
        if self._users.pop(user.name, None) is None:
            print(f"  (!) {user.name} is not in the room.")
            return
        self._blocked = {pair for pair in self._blocked if user.name not in pair}
        user.mediator = None
        print(f"[{self.name}] {user.name} left the room.")

    def block_user(self, blocker, blocked):
        self._blocked.add((blocker.name, blocked.name))
        print(f"[{self.name}] {blocker.name} blocked {blocked.name}.")

    def _allowed(self, sender, receiver):
        return (receiver.name, sender.name) not in self._blocked

    def broadcast(self, sender, message):
        for user in self._users.values():
            if user is not sender and self._allowed(sender, user):
                user.receive(sender.name, message, private=False)

    def send_private(self, sender, receiver_name, message):
        receiver = self._users.get(receiver_name)
        if receiver is None:
            print(f"  (!) {receiver_name} is not in the room.")
        elif not self._allowed(sender, receiver):
            print(f"  (!) Message from {sender.name} to {receiver_name} was blocked.")
        else:
            receiver.receive(sender.name, message, private=True)


class User(ABC):
    """Colleague: knows only the mediator, never other users."""

    role = "User"

    def __init__(self, name):
        self.name = name
        self.mediator = None

    def send(self, message):
        if self.mediator is None:
            print(f"  (!) {self.name} is not in a chat room.")
            return
        print(f"{self.name} (broadcast): {message}")
        self.mediator.broadcast(self, message)

    def send_private(self, receiver_name, message):
        if self.mediator is None:
            print(f"  (!) {self.name} is not in a chat room.")
            return
        print(f"{self.name} -> {receiver_name} (private): {message}")
        self.mediator.send_private(self, receiver_name, message)

    def receive(self, sender_name, message, private):
        tag = "PRIVATE" if private else "BROADCAST"
        print(f"    {self.name} received [{tag}] from {sender_name}: {message}")


class Student(User):
    role = "Student"


class Teacher(User):
    role = "Teacher"


class Moderator(User):
    role = "Moderator"


if __name__ == "__main__":
    room = ChatRoom("Design Patterns Room")
    ali = Student("Ali")
    sara = Student("Sara")
    sidra = Teacher("Ms. Sidra")
    mod = Moderator("Mod_Hamza")

    for u in (ali, sara, sidra, mod):
        room.add_user(u)

    print("\n--- Broadcast message ---")
    sidra.send("Assignment 4 is due today.")

    print("\n--- Private message ---")
    ali.send_private("Sara", "Can you share your notes?")

    print("\n--- Sara blocks Ali ---")
    room.block_user(sara, ali)
    ali.send_private("Sara", "Hello again?")
    ali.send("Does anyone have the slides?")

    print("\n--- Sara leaves, then Ali tries to message her ---")
    room.remove_user(sara)
    ali.send_private("Sara", "Are you there?")

    print("\n--- Edge cases ---")
    sara.send("Can I still talk?")          # Sara left, so she cannot send
    room.add_user(Student("Ali"))           # duplicate name rejected
    room.remove_user(sara)                  # already removed