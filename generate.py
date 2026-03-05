import sys

from crossword import *


class CrosswordCreator():

    def __init__(self, crossword):
        """
        Create new CSP crossword generate.
        """
        self.crossword = crossword
        self.domains = {
            var: self.crossword.words.copy()
            for var in self.crossword.variables
        }

    def letter_grid(self, assignment):
        """
        Return 2D array representing a given assignment.
        """
        letters = [
            [None for _ in range(self.crossword.width)]
            for _ in range(self.crossword.height)
        ]
        for variable, word in assignment.items():
            direction = variable.direction
            for k in range(len(word)):
                i = variable.i + (k if direction == Variable.DOWN else 0)
                j = variable.j + (k if direction == Variable.ACROSS else 0)
                letters[i][j] = word[k]
        return letters

    def print(self, assignment):
        """
        Print crossword assignment to the terminal.
        """
        letters = self.letter_grid(assignment)
        for i in range(self.crossword.height):
            for j in range(self.crossword.width):
                if self.crossword.structure[i][j]:
                    print(letters[i][j] or " ", end="")
                else:
                    print("█", end="")
            print()

    def save(self, assignment, filename):
        """
        Save crossword assignment to an image file.
        """
        from PIL import Image, ImageDraw, ImageFont
        cell_size = 100
        cell_border = 2
        interior_size = cell_size - 2 * cell_border
        letters = self.letter_grid(assignment)

        # Create a blank canvas
        img = Image.new(
            "RGBA",
            (self.crossword.width * cell_size,
             self.crossword.height * cell_size),
            "black"
        )
        font = ImageFont.truetype("assets/fonts/OpenSans-Regular.ttf", 80)
        draw = ImageDraw.Draw(img)

        for i in range(self.crossword.height):
            for j in range(self.crossword.width):

                rect = [
                    (j * cell_size + cell_border,
                     i * cell_size + cell_border),
                    ((j + 1) * cell_size - cell_border,
                     (i + 1) * cell_size - cell_border)
                ]
                if self.crossword.structure[i][j]:
                    draw.rectangle(rect, fill="white")
                    if letters[i][j]:
                        _, _, w, h = draw.textbbox((0, 0), letters[i][j], font=font)
                        draw.text(
                            (rect[0][0] + ((interior_size - w) / 2),
                             rect[0][1] + ((interior_size - h) / 2) - 10),
                            letters[i][j], fill="black", font=font
                        )

        img.save(filename)

    def solve(self):
        """
        Enforce node and arc consistency, and then solve the CSP.
        """
        self.enforce_node_consistency()
        self.ac3()
        return self.backtrack(dict())

    def enforce_node_consistency(self):
        """
        Update `self.domains` such that each variable is node-consistent.
        (Remove any values that are inconsistent with a variable's unary
         constraints; in this case, the length of the word.)
        """
        for v in list(self.domains.copy()):
            for word in list(self.domains[v].copy()):
                # node_consistency here means to be same length of words as of the node variable
                if v.length != len(word):
                    self.domains[v].remove(word)

    def revise(self, x, y):
        """
        Make variable `x` arc consistent with variable `y`.
        To do so, remove values from `self.domains[x]` for which there is no
        possible corresponding value for `y` in `self.domains[y]`.

        Return True if a revision was made to the domain of `x`; return
        False if no revision was made.
        """
        # if no common cell, then no need to modify as none of words in x violate variable y constraints(i.e, arc consistency)
        if self.crossword.overlaps[x, y] is None:
            return False
        i, j = self.crossword.overlaps[x, y]
        revised = False
        # for each wordx, checking the common constraints satisfied for variable y
        for wordx in list(self.domains[x].copy()):
            matched = False
            for wordy in list(self.domains[y].copy()):
                if wordx[i] == wordy[j]:
                    # binary constraint satisfied
                    matched = True
                    break
            # if for given wordx, it could not satisfy binary constraints with y, then simply remove and return revised as True
            if not matched:
                self.domains[x].remove(wordx)
                revised = True

        return revised

    def ac3(self, arcs=None):
        """
        Update `self.domains` such that each variable is arc consistent.
        If `arcs` is None, begin with initial list of all arcs in the problem.
        Otherwise, use `arcs` as the initial list of arcs to make consistent.

        Return True if arc consistency is enforced and no domains are empty;
        return False if one or more domains end up empty.
        """
        if arcs is None:
            arcs = [pair for pair in self.crossword.overlaps]
        # Taking all binary constraints pair variable into a queue
        queue = arcs.copy()
        while len(queue) > 0:
            # one by one taking a constraint
            x, y = queue.pop(0)
            # checking whether any word of x violate binary constraints with y
            if self.revise(x, y):
                # if during revising, none left in variable x domain mean it is unable to get arc consistencies
                if len(self.domains[x]) == 0:
                    return False
                # if not so, then x is queued for further revision with any other variable than y which are neighbors
                for z in list(self.crossword.neighbors(x).copy()):
                    if z is not y:
                        queue.append((z, x))
        return True

    def assignment_complete(self, assignment):
        """
        Return True if `assignment` is complete (i.e., assigns a value to each
        crossword variable); return False otherwise.
        """
        # if total variable in domain gets into assignment, means assignment is completed
        if len(assignment) == len(self.domains):
            return True
        return False

    def consistent(self, assignment):
        """
        Return True if `assignment` is consistent (i.e., words fit in crossword
        puzzle without conflicting characters); return False otherwise.
        """
        for v1 in assignment:
            # if v1 itself is not node-consistent, and in assignement, then whole assignment becomes inconistent
            if v1.length is not len(assignment[v1]):
                return False
            for v2 in assignment:
                # if v2 itself is not node-consistent, and is in assignment then whole assignment becomes inconistent
                if v2.length is not len(assignment[v2]):
                    return False
                # we checking for distinct variables
                if v1 == v2:
                    continue
                # if for any two distinct variable their assignment is not unique, then assignment is inconistent
                if assignment[v1] == assignment[v2]:
                    return False
                if self.crossword.overlaps[v1, v2] is None:
                    continue
                # if two varible has some overlpas then it must satsisfy the binary constraints in the assignments
                i, j = self.crossword.overlaps[v1, v2]
                if assignment[v1][i] != assignment[v2][j]:
                    return False
        return True

    def order_domain_values(self, var, assignment):
        """
        Return a list of values in the domain of `var`, in order by
        the number of values they rule out for neighboring variables.
        The first value in the list, for example, should be the one
        that rules out the fewest values among the neighbors of `var`.
        """
        # arranging domain of var in ascending order of their ruling out power of other neighbour variables
        if var in self.domains.copy():
            # initiallizing with power(ruling out power) with 0
            domain_var = {word: 0 for word in list(self.domains[var].copy())}
            # for each word determining the power
            for word1 in list(self.domains[var].copy()):
                for neighbor_var in list(self.crossword.neighbors(var).copy()):
                    # if the var is not having any common things in neigbors, then it cann't rule out the neighbor
                    if (var, neighbor_var) not in self.crossword.overlaps:
                        continue
                    i, j = self.crossword.overlaps[var, neighbor_var]
                    for word2 in list(self.domains[neighbor_var].copy()):
                        if word1[i] != word2[j]:
                            # if the common char between the two words not match, then increasing ruling power of word1
                            domain_var[word1] += 1

            # rearranging it into ascending order with respect to its ruling out power
            sorted_items = sorted(domain_var.items(), key=lambda item: item[1])
            ordered_domain_values = [x[0] for x in sorted_items]

            return ordered_domain_values

    def select_unassigned_variable(self, assignment):
        """
        Return an unassigned variable not already part of `assignment`.
        Choose the variable with the minimum number of remaining values
        in its domain. If there is a tie, choose the variable with the highest
        degree. If there is a tie, any of the tied variables are acceptable
        return values.
        """
        # first criteria is having least domain of the unassigned_variable to be selected
        least_domain = float('inf')
        # second criteria is having more binary constraint(i.e, having more no. of neighbors)
        highest_degree = -1
        selected_unassigned_variable = None
        for var in list(self.domains.copy()):
            # considering only varaibles which is unassigned
            if var not in assignment:
                count_degree = len(list(self.crossword.neighbors(var).copy()))
                # considering with least domain possible
                if len(self.domains[var]) < least_domain:
                    least_domain = len(self.domains[var])
                    selected_unassigned_variable = var
                #  for two unassigned variables having same least_domain, giving priority according to second criteria(i.e, no. of neighbors)
                elif len(self.domains[var]) == least_domain:
                    if (count_degree > highest_degree):
                        selected_unassigned_variable = var
                        highest_degree = count_degree

        return selected_unassigned_variable

    def backtrack(self, assignment):
        """
        Using Backtracking Search, take as input a partial assignment for the
        crossword and return a complete assignment if possible to do so.

        `assignment` is a mapping from variables (keys) to words (values).

        If no assignment is possible, return None.
        """
        # if at any point assignment is complete, that means it is consistent also, so return it immediately
        if self.assignment_complete(assignment):
            return assignment
        # else selecting a variable
        var = self.select_unassigned_variable(assignment)
        # if the domain is null, then no solution possible, backtrack
        if self.order_domain_values(var, assignment) is None:
            return None
        # else selecting a value in its domain and go ahead by assigning it to the variable
        for value in list(self.order_domain_values(var, assignment)):
            assignment[var] = value
            if self.consistent(assignment):
                # if assignmet is consistent, no problem go further
                result = self.backtrack(assignment)
                # and if we return and get not none, means assignment supports also further assigment of other variables too
                if result is not None:
                    return assignment
                # else if result is none, it means something wrong i made assignment, which effects badly for further assignment, simply do then backtracking
                if var in assignment:
                    del assignment[var]
            # if at the point assigning the variable the value makes inconistent, then it must be removed from assingment immediately
            else:
                if var in assignment:
                    del assignment[var]
        # if we could not return assignment due to any reasons, means we could not find the solution for the cross word puzzle
        return None


def main():

    # Check usage
    if len(sys.argv) not in [3, 4]:
        sys.exit("Usage: python generate.py structure words [output]")

    # Parse command-line arguments
    structure = sys.argv[1]
    words = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) == 4 else None

    # Generate crossword
    crossword = Crossword(structure, words)
    creator = CrosswordCreator(crossword)
    assignment = creator.solve()

    # Print result
    if assignment is None:
        print("No solution.")
    else:
        creator.print(assignment)
        if output:
            creator.save(assignment, output)


if __name__ == "__main__":
    main()
