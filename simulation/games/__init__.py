"""Game rules. House games (slots, roulette, blackjack) share legal()/state()/play(); poker runs whole hands."""
from .blackjack import Blackjack
from .roulette import Roulette
from .slots import Slots


def house_games():
    return {"slots": Slots(), "roulette": Roulette(), "blackjack": Blackjack()}
