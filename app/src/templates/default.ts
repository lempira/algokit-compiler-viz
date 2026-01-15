export const DEFAULT_CONTRACT = `from algopy import ARC4Contract, arc4

class HelloWorld(ARC4Contract):
    """A simple ARC4 contract that greets the caller."""

    @arc4.abimethod
    def hello(self, name: arc4.String) -> arc4.String:
        return "Hello, " + name
`;