from abc import ABC, abstractmethod


class LabelStrategy(ABC):
    @abstractmethod
    def lines(self, toy): ...


class DefaultLabelStrategy(LabelStrategy):
    def lines(self, toy):
        return [toy["name"], f"{toy['parts']} parts"]


class LabelStrategyFactory:
    def create(self):
        return DefaultLabelStrategy()


class LabelPrinter:
    _instance = None

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls(LabelStrategyFactory())
        return cls._instance

    def __init__(self, factory):
        self._strategy = factory.create()

    def print(self, toy):
        print("\n".join(self._strategy.lines(toy)))


LabelPrinter.instance().print({"name": "Wooden train", "parts": 42})
