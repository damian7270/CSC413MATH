# final_weighted: misclassified validation examples

5 random examples for each kind of mistake (true label -> predicted label), out of 76917 validation examples.
p(...) are the model's probabilities for negative / neutral / positive.

## true negative -> predicted neutral (1903 examples in total)

### 1. example 38144 (problem id 7567), p(0.04 / 0.74 / 0.22)

**Problem:** Evaluate $$\lceil\sqrt{5}\rceil + \lceil\sqrt{6}\rceil + \lceil\sqrt{7}\rceil + \cdots + \lceil\sqrt{29}\rceil$$Note: For a real number $x,$ $\lceil x \rceil$ denotes the smallest integer that is greater than or equal to $x.$

**Previous steps** (12 in total, the first 10 are not shown):
> Similarly, $\sqrt{6} \approx 2.449$, so $\lceil\sqrt{6}\rceil = 3.$
> And so on, until I get all the terms in the sum.

**Step being rated:** Alternatively, I can use a shortcut by noticing a pattern.

### 2. example 68859 (problem id 7384), p(0.09 / 0.59 / 0.31)

**Problem:** In triangle $ABC$, $AB = 13$, $AC = 15$, and $BC = 14$.  Let $I$ be the incenter.  The incircle of triangle $ABC$ touches sides $BC$, $AC$, and $AB$ at $D$, $E$, and $F$, respectively.  Find the length of $BI$.

**Previous steps** (8 in total, the first 6 are not shown):
> The other way is to use Heron's formula, which says the area is $\sqrt{s(s-a)(s-b)(s-c)}$, where $a$, $b$, and $c$ are the side lengths.
> So I get $\sqrt{21(21-13)(21-15)(21-14)}$.

**Step being rated:** Equating these two expressions for the area, I can solve for $ID$.

### 3. example 70969 (problem id 423), p(0.17 / 0.57 / 0.26)

**Problem:** The number $85^9 - 21^9 + 6^9$ is divisible by an integer between 2000 and 3000. compute that integer.

**Previous steps** (1 in total):
> This problem looks tricky, since the numbers are very large and it is not clear how to factorize them or find their remainders when divided by a number in the range 2000-3000.

**Step being rated:** One possible approach is to use modular arithmetic, which is a method of finding remainders by using properties of congruence. For example, if we want to find the remainder of $85^9$ when divided by 10, we can use the fact that $85 \equiv 5 \pmod{10}$, which means that 85 and 5 have the same remainder when divided by 10. Therefore, $85^9 \equiv 5^9 \pmod{10}$, and we can easily compute that $5^9 \equiv 5 \pmod{10}$.

### 4. example 34694 (problem id 5974), p(0.02 / 0.53 / 0.45)

**Problem:** Add $1_2 + 11_2 + 111_2 + 1111_2.$ Express your answer in base 2.

**Previous steps** (4 in total, the first 2 are not shown):
> Then, I can add the bits column by column, from right to left, and carry over any overflow to the next column.
> In the rightmost column, I have 1 + 1 + 1 + 1, which is 4 in base 10, but 100 in base 2.

**Step being rated:** So I write 0 in the result and carry over 1 to the next column.

### 5. example 64660 (problem id 423), p(0.26 / 0.52 / 0.22)

**Problem:** The number $85^9 - 21^9 + 6^9$ is divisible by an integer between 2000 and 3000. compute that integer.

**Previous steps** (1 in total):
> This problem looks tricky, since the numbers are very large and it is not clear how to factorize them or find their remainders when divided by a number in the range 2000-3000.

**Step being rated:** One possible strategy is to use modular arithmetic to reduce the numbers modulo some divisor that is easy to work with, and then check if the result is zero. For example, if we divide by 9, we can use the fact that $a^9 \equiv a \pmod 9$ for any integer $a$ (because of Fermat's little theorem).

## true negative -> predicted positive (7266 examples in total)

### 1. example 8164 (problem id 5185), p(0.12 / 0.02 / 0.86)

**Problem:** Compute
\[\sum_{k = 2}^\infty \frac{k - 3}{k(k^2 - 1)}.\]

**Previous steps** (3 in total, the first 1 are not shown):
> I recall that a common technique for splitting fractions is to use partial fraction decomposition, where I try to find constants A, B, and C such that
\[\frac{k - 3}{k(k^2 - 1)} = \frac{A}{k} + \frac{B}{k - 1} + \frac{C}{k + 1}.\]
> To find A, B, and C, I can multiply both sides by the common denominator k(k^2 - 1) and equate the coefficients of the powers of k.

**Step being rated:** This gives me the system of equations
\begin{align*}
A(k - 1)(k + 1) + Bk(k + 1) + Ck(k - 1) &= k - 3 \\
A(k^2 - 1) + Bk(k + 1) + Ck(k - 1) &= k - 3 \\
A + B + C &= 0 \\
A - C &= -1 \\
B &= 1.
\end{align*}

### 2. example 25661 (problem id 1583), p(0.07 / 0.12 / 0.81)

**Problem:** The matrix $\mathbf{A} = \begin{pmatrix} 2 & 3 \\ 5 & d \end{pmatrix}$ satisfies
\[\mathbf{A}^{-1} = k \mathbf{A}\]for some constant $k.$  Enter the ordered pair $(d,k).$

**Previous steps** (6 in total, the first 4 are not shown):
> Let me calculate $\mathbf{A}^2 = \mathbf{A} \mathbf{A} = \begin{pmatrix} 2 & 3 \\ 5 & d \end{pmatrix} \begin{pmatrix} 2 & 3 \\ 5 & d \end{pmatrix} = \begin{pmatrix} 4 + 15 & 6 + 3d \\ 10 + 5d & 15 + d^2 \end{pmatrix}.$
> Now, I can compare the entries of $\mathbf{A}^2$ and $\mathbf{I}.$

**Step being rated:** From the top left corner, I get $4 + 15 = k.$

### 3. example 39052 (problem id 1861), p(0.12 / 0.13 / 0.75)

**Problem:** Find the number of vertical asymptotes in the graph of
\[y = \frac{(x + 8) (x + 5)^2 (x + 1)^3 x^5 (x - 3)^2}{(x + 7) (x + 5)^2 (x + 1) x (x - 3)^3 (x - 4)}.\]

**Previous steps:** none, this is the first step

**Step being rated:** To find the vertical asymptotes of a rational function, I need to find the values of x that make the denominator equal to zero, but not the numerator.

### 4. example 47890 (problem id 1465), p(0.44 / 0.09 / 0.47)

**Problem:** Express $\frac{6!+4!}{5!}$ as a mixed number.

**Previous steps** (4 in total, the first 2 are not shown):
> I recall that a factorial is the product of all positive integers from 1 to that number, so 6! is 6 times 5 times 4 times 3 times 2 times 1, and so on.
> So I rewrite the fraction as $\frac{6\times 5\times 4\times 3\times 2\times 1+4\times 3\times 2\times 1}{5\times 4\times 3\times 2\times 1}$.

**Step being rated:** Now I can see that the denominator is a factor of both terms in the numerator, so I can cancel it out completely.

### 5. example 46062 (problem id 649), p(0.45 / 0.09 / 0.47)

**Problem:** Find all 6-digit multiples of 22 of the form $5d5,\!22e$ where $d$ and $e$ are digits. What is the maximum value of $d$?

**Previous steps** (3 in total, the first 1 are not shown):
> Since the last digit is 2, the number is even, so we only need to check the divisibility by 11 rule.
> The divisibility by 11 rule says that the difference between the sum of the odd-positioned digits and the sum of the even-positioned digits must be divisible by 11.

**Step being rated:** In this case, the sum of the odd-positioned digits is $5 + 2 + e$, and the sum of the even-positioned digits is $5 + d + 2$.

## true neutral -> predicted negative (1752 examples in total)

### 1. example 69237 (problem id 9468), p(0.89 / 0.04 / 0.08)

**Problem:** In how many ways can the digits of $45,\!520$ be arranged to form a 5-digit number?  (Remember, numbers cannot begin with 0.)

**Previous steps** (7 in total, the first 5 are not shown):
> For example, $45,\!520$ and $45,\!520$ are the same number, even though they are different arrangements of the digits.
> To correct for this overcounting, I have to divide by the number of ways I can rearrange the repeated digits within each permutation.

**Step being rated:** There are $2! = 2$ ways to rearrange the two $5$s, and $2! = 2$ ways to rearrange the two $0$s, so I have to divide by $2! \cdot 2! = 4$.

### 2. example 33320 (problem id 6684), p(0.61 / 0.13 / 0.26)

**Problem:** Let $x,$ $y,$ $z$ be nonnegative real numbers.  Let
\begin{align*}
A &= \sqrt{x + 2} + \sqrt{y + 5} + \sqrt{z + 10}, \\
B &= \sqrt{x + 1} + \sqrt{y + 1} + \sqrt{z + 1}.
\end{align*}Find the minimum value of $A^2 - B^2.$

**Previous steps** (1 in total):
> I notice that $A^2 - B^2$ has the form of a difference of squares, so I can rewrite it as $(A - B)(A + B).$

**Step being rated:** To find the minimum value of this expression, I need to minimize both factors, $A - B$ and $A + B.$

### 3. example 71358 (problem id 373), p(0.60 / 0.01 / 0.39)

**Problem:** The Bank of Springfield's Super High Yield savings account compounds annually at a rate of one percent.  If Lisa invests 1000 dollars in one of these accounts, then how much interest will she earn after five years?  (Give your answer to the nearest dollar.)

**Previous steps** (3 in total, the first 1 are not shown):
> And we want to know how much interest is earned after 5 years.
> So the amount of interest earned each year is $1000 * 0.01 = 10$.

**Step being rated:** But we can't just multiply that by 5 to get the total interest, because the account compounds annually.

### 4. example 50351 (problem id 9430), p(0.53 / 0.28 / 0.19)

**Problem:** What is the smallest three-digit number in Pascal's triangle?

**Previous steps** (3 in total, the first 1 are not shown):
> The first few rows are:

       1
     1   1
   1   2   1
 1   3   3   1
1   4   6   4   1
...
> I want to find the smallest three-digit number in this triangle.

**Step being rated:** It looks like the numbers in each row increase from the left and right edges to the middle, where they reach a maximum.

### 5. example 39456 (problem id 9254), p(0.41 / 0.28 / 0.31)

**Problem:** Eugene, Brianna, and Katie are going on a run. Eugene runs at a rate of 4 miles per hour. If Brianna runs $\frac{2}{3}$ as fast as Eugene, and Katie runs $\frac{7}{5}$ as fast as Brianna, how fast does Katie run?

**Previous steps** (8 in total, the first 6 are not shown):
> Again, I multiply the numerators and the denominators, so $\frac{7}{5} \times \frac{8}{3} = \frac{7 \times 8}{5 \times 3} = \frac{56}{15}$.
> That means Katie runs at $\frac{56}{15}$ miles per hour, which is about 3.73 miles per hour.

**Step being rated:** I could also write this as a mixed number, by dividing 56 by 15 and writing the remainder as a fraction, so $\frac{56}{15} = 3 \frac{11}{15}$.

## true neutral -> predicted positive (3039 examples in total)

### 1. example 21991 (problem id 7328), p(0.08 / 0.02 / 0.90)

**Problem:** Let $\ell$ be the line in space through the points $(0,0,1)$ and $(1,1,1).$  Let $d$ be the length of the shortest possible path that begins at the origin, travels to a point on $\ell,$ then ends at the point $(1,0,0).$  Enter $d^2.$

**Previous steps** (9 in total, the first 7 are not shown):
> That is, $x + y + 0 = 0.$
> Since $(x,y,1)$ is on $\ell,$ I also need to have $x = y.$

**Step being rated:** So, $2x = 0$ and $x = y = 0.$

### 2. example 28599 (problem id 9207), p(0.05 / 0.24 / 0.71)

**Problem:** What is the domain of the function $$w(x) = \sqrt{x-2} + \sqrt[3]{x-3}~?$$ Express your answer in interval notation.

**Previous steps** (3 in total, the first 1 are not shown):
> I know that the square root of a negative number is undefined, so I want to avoid that.
> That means I need x-2 to be greater than or equal to zero, or x >= 2.

**Step being rated:** I also know that the cube root of any number is defined, even if it is negative.

### 3. example 14329 (problem id 6744), p(0.15 / 0.28 / 0.57)

**Problem:** Jenny's grandmother has $24$ cats.  Seventeen of the cats do not catch mice.  Ten of the cats have black fur.  What is the smallest possible number of cats that do not catch mice that have black fur?

**Previous steps** (3 in total, the first 1 are not shown):
> That means I want to maximize the number of cats that do not catch mice that have other fur colors, or the number of cats that catch mice that have black fur.
> I know that there are $17$ cats that do not catch mice, and $10$ cats that have black fur.

**Step being rated:** I also know that there are $24$ cats in total, so I can use that to find the number of cats that catch mice or have other fur colors.

### 4. example 56111 (problem id 656), p(0.01 / 0.49 / 0.50)

**Problem:** Let \[f(x) = \left\{
\begin{array}{cl}
-x + 3 & \text{if } x \le 0, \\
2x - 5 & \text{if } x > 0.
\end{array}
\right.\]How many solutions does the equation $f(f(x)) = 4$ have?

**Previous steps:** none, this is the first step

**Step being rated:** This is a piecewise function, meaning that it has different rules for different parts of the domain.

### 5. example 50146 (problem id 7987), p(0.17 / 0.36 / 0.47)

**Problem:** A polynomial with integer coefficients is of the form
\[x^4 + a_3 x^3 + a_2 x^2 + a_1 x + 4 = 0.\]Enter all the possible integer roots of this polynomial, separated by commas.

**Previous steps:** none, this is the first step

**Step being rated:** I recognize this as an application of the rational root theorem, which says that any rational root of the polynomial must be of the form p/q, where p is a factor of the constant term and q is a factor of the leading coefficient.

## true positive -> predicted negative (9332 examples in total)

### 1. example 11559 (problem id 642), p(0.91 / 0.02 / 0.07)

**Problem:** A particular number written in base 3 requires three digits (${\_ \_ \_}_3$). When the number is written in base 3 and 4, the digits are the reverse of each other. What is this number expressed in base 10?

**Previous steps** (2 in total):
> To solve this problem, I need to find a number that has three digits in both base 3 and base 4, and the digits are the reverse of each other in the two bases.
> I can start by trying some examples of numbers with three digits in base 3 and see what they look like in base 4.

**Step being rated:** The smallest three-digit number in base 3 is 100, which means $1 \cdot 3^2 + 0 \cdot 3^1 + 0 \cdot 3^0 = 9$ in base 10. In base 4, 9 is written as 21, since $2 \cdot 4^1 + 1 \cdot 4^0 = 9$. This is not a match, since the digits are not the reverse of each other.

### 2. example 73040 (problem id 9285), p(0.80 / 0.01 / 0.19)

**Problem:** Find all real values of $x$ that satisfy $x + \frac{45}{x-4} = -10.$

Enter all the solutions, separated by commas.

**Previous steps** (7 in total, the first 5 are not shown):
> Now I have a quadratic equation, which I can try to factor.
> I look for two numbers that multiply to $5$ and add to $6$.

**Step being rated:** I see that $5$ and $1$ work, so I can write $x^2 + 6x + 5 = (x+5)(x+1) = 0$.

### 3. example 17369 (problem id 6908), p(0.74 / 0.03 / 0.23)

**Problem:** The sequence 2, 3, 5, 6, 7, 10, 11, $\ldots$ contains all the positive integers from least to greatest that are neither squares nor cubes. What is the $400^{\mathrm{th}}$ term of the sequence?

**Previous steps** (2 in total):
> I notice that the sequence skips the numbers that are perfect squares, like 1, 4, 9, 16, etc., and also the numbers that are perfect cubes, like 8, 27, 64, etc.
> I wonder how many perfect squares and perfect cubes are there between 1 and 400, since those are the numbers that the sequence skips.

**Step being rated:** I recall that the square root of 400 is 20, so there are 20 perfect squares between 1 and 400, namely 1, 4, 9, 16, ..., 400.

### 4. example 34287 (problem id 7328), p(0.63 / 0.14 / 0.24)

**Problem:** Let $\ell$ be the line in space through the points $(0,0,1)$ and $(1,1,1).$  Let $d$ be the length of the shortest possible path that begins at the origin, travels to a point on $\ell,$ then ends at the point $(1,0,0).$  Enter $d^2.$

**Previous steps** (2 in total):
> To visualize the problem, I draw a sketch of the line $\ell$ and the points involved.
> I label the point on $\ell$ that I want to find as $P.$

**Step being rated:** The shortest possible path from the origin to $P$ is the line segment $\overline{OP},$ which is perpendicular to $\ell.$

### 5. example 18226 (problem id 6526), p(0.61 / 0.07 / 0.32)

**Problem:** The function $f(x)$ satisfies $f(1) = 1$ and
\[f(x + y) = 3^y f(x) + 2^x f(y)\]for all real numbers $x$ and $y.$  Find the function $f(x).$

**Previous steps** (3 in total, the first 1 are not shown):
> I notice that the function $f(x)$ is always multiplied by a power of 2 or 3, depending on the argument.
> I wonder what happens if I plug in $y = 0,$ since that would make the power of 3 vanish.

**Step being rated:** If I do that, I get $f(x) = f(x + 0) = 3^0 f(x) + 2^x f(0) = f(x) + 2^x f(0),$ which implies that $f(0) = 0.$

## true positive -> predicted neutral (7347 examples in total)

### 1. example 8456 (problem id 5684), p(0.00 / 0.75 / 0.25)

**Problem:** For $\{1, 2, 3, \ldots, n\}$ and each of its non-empty subsets a unique alternating sum is defined as follows. Arrange the numbers in the subset in decreasing order and then, beginning with the largest, alternately add and subtract successive numbers. For example, the alternating sum for $\{1, 2, 3, 6,9\}$ is $9-6+3-2+1=5$ and for $\{5\}$ it is simply $5$. Find the sum of all such alternating sums for $n=7$.

**Previous steps:** none, this is the first step

**Step being rated:** This problem involves finding a way to systematically generate all the non-empty subsets of $\{1, 2, 3, \ldots, 7\}$ and compute their alternating sums.

### 2. example 6829 (problem id 5226), p(0.00 / 0.71 / 0.29)

**Problem:** Let $n$ be a positive integer.  The sequence $(x_k)$ is defined by $x_0 = 0,$ $x_1 = 1,$ and
\[x_{k + 2} = \frac{(n - 1) x_{k + 1} - (n - k) x_k}{k + 1}\]for $k \ge 0.$  Find $x_0 + x_1 + x_2 + \dotsb$ as a function of $n.$

**Previous steps** (3 in total, the first 1 are not shown):
> This reminds me of Fibonacci numbers, but the coefficients are different and depend on $n$ and $k.$
> I also notice that the sequence starts with $x_0 = 0$ and $x_1 = 1,$ which are the same as the first two Fibonacci numbers.

**Step being rated:** I wonder if there is a connection between this sequence and the Fibonacci sequence.

### 3. example 24385 (problem id 5974), p(0.01 / 0.70 / 0.29)

**Problem:** Add $1_2 + 11_2 + 111_2 + 1111_2.$ Express your answer in base 2.

**Previous steps:** none, this is the first step

**Step being rated:** This is a problem about adding binary numbers, which are numbers written in base 2 using only zeros and ones.

### 4. example 58745 (problem id 443), p(0.06 / 0.56 / 0.37)

**Problem:** Eleanor is making chocolate chip cookies for her friends. If she divides the cookies equally among $11$ of her friends, she'll have $4$ cookies left over. If she divides the cookies equally among $7$ of her friends, she'll have $1$ cookie left over. Assuming that Eleanor made fewer than $100$ cookies, what is the sum of the possible numbers of cookies that she could have made?

**Previous steps** (8 in total, the first 6 are not shown):
> One such solution is $c = 4$.
> Then I plug that into the other equation and see if it works: $4 \equiv 1 \pmod{7}$.

**Step being rated:** This is not true, so I need to adjust $c$ by adding multiples of $11$ until I get a solution to the second equation.

### 5. example 69954 (problem id 423), p(0.35 / 0.40 / 0.26)

**Problem:** The number $85^9 - 21^9 + 6^9$ is divisible by an integer between 2000 and 3000. compute that integer.

**Previous steps** (1 in total):
> This problem looks tricky, since the numbers are very large and it is not clear how to factorize them or find their remainders when divided by a number in the range 2000-3000.

**Step being rated:** One thing I notice is that the exponents are all odd, so maybe I can use some algebraic identities involving differences or sums of cubes, such as $a^3 - b^3 = (a-b)(a^2+ab+b^2)$ or $a^3 + b^3 = (a+b)(a^2-ab+b^2)$.
