import random
from typing import Dict, List, Tuple

# Symbols used in Langur Burja
SYMBOLS = ["Air", "Water", "Earth", "Fire", "Light", "Shadow"]

class LangurBurjaGame:
    def __init__(self, num_dice: int = 6):
        """Initialize the game with specified number of dice."""
        self.num_dice = num_dice
        self.dice_results = []
        self.symbol_counts = {}

    def roll_dice(self) -> List[str]:
        """Roll the dice and return the results."""
        self.dice_results = [random.choice(SYMBOLS) for _ in range(self.num_dice)]
        self._count_symbols()
        return self.dice_results

    def _count_symbols(self) -> None:
        """Count occurrences of each symbol in the dice results."""
        self.symbol_counts = {symbol: self.dice_results.count(symbol) for symbol in SYMBOLS}

    def get_results(self) -> Dict[str, int]:
        """Get the count of each symbol from the last roll."""
        return self.symbol_counts

    def calculate_payout(self, bet_symbol: str, bet_amount: float) -> float:
        """Calculate payout based on the bet symbol and amount."""
        if bet_symbol not in SYMBOLS:
            return 0

        # If the symbol appeares on dice, player wins according to count
        symbol_count = self.symbol_counts.get(bet_symbol, 0)

        if symbol_count == 0:
            return 0 # Player loses their bet

        # Traditional payout is bet amount x number of occurrences
        payout = bet_amount * symbol_count

        return payout

    def calculate_multiple_bets(self, bets: Dict[str, float]) -> Dict[str, Dict]:
        """Calculate payouts for multiple bets.
        Args: 
            bets: Dictionary with symbols as key and bet amount as value

        Returns:
            Dictionary with results for each bet
        """
        results = {}

        for symbol, amount in bets.items():
            if symbol in SYMBOLS and amount > 0:
                symbol_count = self.symbol_counts.get(symbol,0)
                payout = amount * symbol_count if symbol_count > 0 else 0
                win = symbol_count > 0

                results[symbol] = {
                        "bet_amount": amount,
                        "symbol_count": symbol_count,
                        "payout": payout,
                        "win": win
                        }
                return results

if __name__ == "__main__":
    game = LangurBurjaGame()

    #Roll the dice
    roll = game.roll_dice()
    print("Dice roll: ", roll)

    results = game.get_results()
    print("Symbol counts: ", results)

    bet_symbol = "Air"
    bet_amount = 100
    payout = game.calculate_payout(bet_symbol, bet_amount)
    print(f"Bet on {bet_symbol} with {bet_amount} -> Payout: {payout}")



