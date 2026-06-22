import copy
import sys

# Piece representations (positive for white, negative for black)
EMPTY = 0
PAWN = 1
KNIGHT = 2
BISHOP = 3
ROOK = 4
QUEEN = 5
KING = 6

WHITE = 1
BLACK = -1

class ChessBoard:
    def __init__(self):
        # Standard starting position
        self.board = [
            [-ROOK, -KNIGHT, -BISHOP, -QUEEN, -KING, -BISHOP, -KNIGHT, -ROOK],  # 8
            [-PAWN, -PAWN, -PAWN, -PAWN, -PAWN, -PAWN, -PAWN, -PAWN],          # 7
            [EMPTY] * 8,  # 6
            [EMPTY] * 8,  # 5
            [EMPTY] * 8,  # 4
            [EMPTY] * 8,  # 3
            [PAWN, PAWN, PAWN, PAWN, PAWN, PAWN, PAWN, PAWN],                  # 2
            [ROOK, KNIGHT, BISHOP, QUEEN, KING, BISHOP, KNIGHT, ROOK]           # 1
        ]
        self.castling_rights = {'K': True, 'Q': True, 'k': True, 'q': True}
        self.en_passant = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self.current_player = WHITE
        self.move_history = []  # For undoing and repetition detection

    def copy(self):
        return copy.deepcopy(self)

    def get_piece(self, row, col):
        return self.board[row][col]

    def is_valid_pos(self, row, col):
        return 0 <= row < 8 and 0 <= col < 8

    def generate_pseudo_legal_moves(self):
        """Generate all possible moves without checking if king is in check."""
        moves = []
        for r in range(8):
            for c in range(8):
                piece = self.get_piece(r, c)
                if piece != EMPTY and (piece > 0) == (self.current_player == WHITE):
                    ptype = abs(piece)
                    if ptype == PAWN:
                        moves.extend(self.pawn_moves(r, c))
                    elif ptype == KNIGHT:
                        moves.extend(self.knight_moves(r, c))
                    elif ptype == BISHOP:
                        moves.extend(self.bishop_moves(r, c))
                    elif ptype == ROOK:
                        moves.extend(self.rook_moves(r, c))
                    elif ptype == QUEEN:
                        moves.extend(self.queen_moves(r, c))
                    elif ptype == KING:
                        moves.extend(self.king_moves(r, c))
        return moves

    def generate_legal_moves(self):
        """Filter pseudo-legal moves to those that don't leave king in check."""
        legal_moves = []
        pseudo_moves = self.generate_pseudo_legal_moves()
        for move in pseudo_moves:
            if self.make_move(*move):  # make_move returns True if successful
                # Check if king is safe after move
                if not self.is_in_check():
                    legal_moves.append(move)
                self.undo_move()
        return legal_moves

    def pawn_moves(self, row, col):
        moves = []
        direction = -1 if self.current_player == WHITE else 1
        start_row = 6 if self.current_player == WHITE else 1

        # Single step forward
        if self.is_valid_pos(row + direction, col) and self.get_piece(row + direction, col) == EMPTY:
            moves.append((row, col, row + direction, col))
            # Double step
            if row == start_row and self.is_valid_pos(row + 2 * direction, col) and self.get_piece(row + 2 * direction, col) == EMPTY:
                moves.append((row, col, row + 2 * direction, col))

        # Captures
        for dc in [-1, 1]:
            nr, nc = row + direction, col + dc
            if self.is_valid_pos(nr, nc):
                target = self.get_piece(nr, nc)
                if target != EMPTY and (target > 0) != (self.current_player > 0):
                    moves.append((row, col, nr, nc))
                # En passant
                if self.en_passant and (nr, nc) == self.en_passant:
                    moves.append((row, col, nr, nc))
        return moves

    def knight_moves(self, row, col):
        moves = []
        deltas = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
        for dr, dc in deltas:
            nr, nc = row + dr, col + dc
            if self.is_valid_pos(nr, nc):
                target = self.get_piece(nr, nc)
                if target == EMPTY or (target > 0) != (self.current_player > 0):
                    moves.append((row, col, nr, nc))
        return moves

    def bishop_moves(self, row, col):
        return self.sliding_moves(row, col, [(-1, -1), (-1, 1), (1, -1), (1, 1)])

    def rook_moves(self, row, col):
        return self.sliding_moves(row, col, [(-1, 0), (1, 0), (0, -1), (0, 1)])

    def queen_moves(self, row, col):
        return self.bishop_moves(row, col) + self.rook_moves(row, col)

    def sliding_moves(self, row, col, directions):
        moves = []
        for dr, dc in directions:
            r, c = row + dr, col + dc
            while self.is_valid_pos(r, c):
                target = self.get_piece(r, c)
                if target == EMPTY:
                    moves.append((row, col, r, c))
                else:
                    if (target > 0) != (self.current_player > 0):
                        moves.append((row, col, r, c))
                    break
                r += dr
                c += dc
        return moves

    def king_moves(self, row, col):
        moves = []
        deltas = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        for dr, dc in deltas:
            nr, nc = row + dr, col + dc
            if self.is_valid_pos(nr, nc):
                target = self.get_piece(nr, nc)
                if target == EMPTY or (target > 0) != (self.current_player > 0):
                    moves.append((row, col, nr, nc))

        # Castling
        if self.current_player == WHITE:
            king_row = 7
            if self.castling_rights['K'] and all(self.get_piece(king_row, c) == EMPTY for c in [5, 6]) and \
               not self.is_attacked(king_row, 4) and not self.is_attacked(king_row, 5) and not self.is_attacked(king_row, 6):
                moves.append((king_row, 4, king_row, 6))
            if self.castling_rights['Q'] and all(self.get_piece(king_row, c) == EMPTY for c in [1, 2, 3]) and \
               not self.is_attacked(king_row, 4) and not self.is_attacked(king_row, 3) and not self.is_attacked(king_row, 2):
                moves.append((king_row, 4, king_row, 2))
        else:
            king_row = 0
            if self.castling_rights['k'] and all(self.get_piece(king_row, c) == EMPTY for c in [5, 6]) and \
               not self.is_attacked(king_row, 4) and not self.is_attacked(king_row, 5) and not self.is_attacked(king_row, 6):
                moves.append((king_row, 4, king_row, 6))
            if self.castling_rights['q'] and all(self.get_piece(king_row, c) == EMPTY for c in [1, 2, 3]) and \
               not self.is_attacked(king_row, 4) and not self.is_attacked(king_row, 3) and not self.is_attacked(king_row, 2):
                moves.append((king_row, 4, king_row, 2))
        return moves

    def is_attacked(self, row, col, attacker_color=None):
        """Check if square is attacked by opponent (or specified color)."""
        if attacker_color is None:
            attacker_color = -self.current_player
        # Pawn attacks
        dir_pawn = -1 if attacker_color == WHITE else 1
        for dc in [-1, 1]:
            pr, pc = row - dir_pawn, col + dc
            if self.is_valid_pos(pr, pc) and self.get_piece(pr, pc) == PAWN * attacker_color:
                return True
        # Knight attacks
        knight_deltas = [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]
        for dr, dc in knight_deltas:
            nr, nc = row + dr, col + dc
            if self.is_valid_pos(nr, nc) and self.get_piece(nr, nc) == KNIGHT * attacker_color:
                return True
        # Sliding pieces (Queen, Rook, Bishop) + King
        directions = [(-1,-1),(-1,1),(1,-1),(1,1),(-1,0),(1,0),(0,-1),(0,1)]
        for dr, dc in directions:
            r, c = row + dr, col + dc
            while self.is_valid_pos(r, c):
                piece = self.get_piece(r, c)
                if piece != EMPTY:
                    ptype = abs(piece)
                    color_match = (piece > 0) == (attacker_color > 0)
                    if color_match:
                        if ptype == KING and max(abs(dr), abs(dc)) == 1:
                            return True
                        if ptype == QUEEN or \
                           (ptype == ROOK and dr * dc == 0) or \
                           (ptype == BISHOP and dr * dc != 0):
                            return True
                    break
                r += dr
                c += dc
        return False

    def make_move(self, from_row, from_col, to_row, to_col, promotion=QUEEN):
        """Make a move. Returns True if move was made."""
        piece = self.get_piece(from_row, from_col)
        if piece == EMPTY or (piece > 0) != (self.current_player == WHITE):
            return False

        # Save state
        self.move_history.append((
            copy.deepcopy(self.board),
            dict(self.castling_rights),
            self.en_passant,
            self.halfmove_clock,
            self.fullmove_number
        ))

        captured = self.get_piece(to_row, to_col)

        # Perform move
        self.board[to_row][to_col] = piece
        self.board[from_row][from_col] = EMPTY

        # Pawn promotion
        if abs(piece) == PAWN and (to_row == 0 or to_row == 7):
            self.board[to_row][to_col] = promotion * self.current_player

        # En passant capture
        if abs(piece) == PAWN and self.en_passant == (to_row, to_col):
            self.board[from_row][to_col] = EMPTY  # Remove captured pawn

        # Castling rook move
        if abs(piece) == KING and abs(from_col - to_col) == 2:
            if to_col > from_col:  # Kingside
                self.board[from_row][5] = self.board[from_row][7]
                self.board[from_row][7] = EMPTY
            else:  # Queenside
                self.board[from_row][3] = self.board[from_row][0]
                self.board[from_row][0] = EMPTY

        # Update castling rights
        if abs(piece) == KING:
            if self.current_player == WHITE:
                self.castling_rights['K'] = self.castling_rights['Q'] = False
            else:
                self.castling_rights['k'] = self.castling_rights['q'] = False
        elif abs(piece) == ROOK:
            if from_row == 7:
                if from_col == 0: self.castling_rights['Q'] = False
                if from_col == 7: self.castling_rights['K'] = False
            elif from_row == 0:
                if from_col == 0: self.castling_rights['q'] = False
                if from_col == 7: self.castling_rights['k'] = False

        # Update en passant
        self.en_passant = None
        if abs(piece) == PAWN and abs(from_row - to_row) == 2:
            self.en_passant = ((from_row + to_row) // 2, from_col)

        # Clocks
        if abs(piece) == PAWN or captured != EMPTY:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1
        if self.current_player == BLACK:
            self.fullmove_number += 1

        self.current_player = -self.current_player
        return True

    def undo_move(self):
        if not self.move_history:
            return False
        (self.board, self.castling_rights, self.en_passant,
         self.halfmove_clock, self.fullmove_number) = self.move_history.pop()
        self.current_player = -self.current_player
        return True

    def is_in_check(self):
        """Is current player's king in check?"""
        king_row, king_col = None, None
        for r in range(8):
            for c in range(8):
                if self.get_piece(r, c) == KING * self.current_player:
                    king_row, king_col = r, c
                    break
        if king_row is None:
            return False
        return self.is_attacked(king_row, king_col)

    def is_checkmate(self):
        if not self.is_in_check():
            return False
        return len(self.generate_legal_moves()) == 0

    def is_stalemate(self):
        if self.is_in_check():
            return False
        return len(self.generate_legal_moves()) == 0

    def evaluate_board(self):
        """Simple material + basic positional evaluation."""
        piece_values = {
            PAWN: 100,
            KNIGHT: 320,
            BISHOP: 330,
            ROOK: 500,
            QUEEN: 900,
            KING: 20000
        }
        score = 0
        for r in range(8):
            for c in range(8):
                p = abs(self.get_piece(r, c))
                if p != EMPTY:
                    val = piece_values[p]
                    score += val if self.get_piece(r, c) > 0 else -val
        return score

def alpha_beta_search(board, depth, alpha, beta, maximizing_player):
    """Minimax with alpha-beta pruning."""
    if depth == 0 or board.is_checkmate() or board.is_stalemate():
        return board.evaluate_board()

    moves = board.generate_legal_moves()
    if not moves:
        return board.evaluate_board()

    if maximizing_player:  # Maximizing (White)
        max_eval = float('-inf')
        for move in moves:
            board.make_move(*move)
            eval_score = alpha_beta_search(board, depth - 1, alpha, beta, False)
            board.undo_move()
            max_eval = max(max_eval, eval_score)
            alpha = max(alpha, eval_score)
            if beta <= alpha:
                break
        return max_eval
    else:  # Minimizing (Black)
        min_eval = float('inf')
        for move in moves:
            board.make_move(*move)
            eval_score = alpha_beta_search(board, depth - 1, alpha, beta, True)
            board.undo_move()
            min_eval = min(min_eval, eval_score)
            beta = min(beta, eval_score)
            if beta <= alpha:
                break
        return min_eval

def find_best_move(board, depth=3):
    """Find best move for current player using alpha-beta."""
    best_move = None
    best_value = float('-inf') if board.current_player == WHITE else float('inf')
    moves = board.generate_legal_moves()

    for move in moves:
        board.make_move(*move)
        value = alpha_beta_search(board, depth - 1, float('-inf'), float('inf'), board.current_player != WHITE)
        board.undo_move()

        if (board.current_player == WHITE and value > best_value) or \
           (board.current_player == BLACK and value < best_value):
            best_value = value
            best_move = move
    return best_move

def print_board(board):
    symbols = {
        EMPTY: ' .',
        PAWN*WHITE: ' P', KNIGHT*WHITE: ' N', BISHOP*WHITE: ' B', ROOK*WHITE: ' R', QUEEN*WHITE: ' Q', KING*WHITE: ' K',
        PAWN*BLACK: ' p', KNIGHT*BLACK: ' n', BISHOP*BLACK: ' b', ROOK*BLACK: ' r', QUEEN*BLACK: ' q', KING*BLACK: ' k'
    }
    print("   a  b  c  d  e  f  g  h")
    for r in range(8):
        row_str = f"{8 - r} "
        for c in range(8):
            row_str += symbols[board.get_piece(r, c)]
        print(row_str)
    print("   a  b  c  d  e  f  g  h\n")

def main():
    board = ChessBoard()
    print("Chess with Alpha-Beta Pruning AI (depth=3). Human plays White.")
    print("Moves: e.g., e2e4. Type 'quit' to exit.\n")

    while True:
        print_board(board)

        if board.is_checkmate():
            winner = "Black" if board.current_player == WHITE else "White"
            print(f"Checkmate! {winner} wins!")
            break
        if board.is_stalemate():
            print("Stalemate! Draw.")
            break

        if board.current_player == WHITE:
            print("White's turn (Human)")
            move_input = input("Enter move (e.g. e2e4 or quit): ").strip().lower()
            if move_input == 'quit':
                break
            if len(move_input) < 4:
                print("Invalid format. Use e.g. e2e4")
                continue
            try:
                from_col = ord(move_input[0]) - ord('a')
                from_row = 8 - int(move_input[1])
                to_col = ord(move_input[2]) - ord('a')
                to_row = 8 - int(move_input[3])
                if not (0 <= from_row < 8 and 0 <= from_col < 8 and 0 <= to_row < 8 and 0 <= to_col < 8):
                    raise ValueError
                board.make_move(from_row, from_col, to_row, to_col)
            except:
                print("Invalid move or format.")
                continue
        else:
            print("Black's turn (AI thinking...)")
            best_move = find_best_move(board, depth=3)
            if best_move:
                fr, fc, tr, tc = best_move
                board.make_move(fr, fc, tr, tc)
                print(f"AI played: {chr(ord('a') + fc)}{8 - fr}{chr(ord('a') + tc)}{8 - tr}")
            else:
                print("No legal moves.")
                break

if __name__ == "__main__":
    main()