---
title: Packing Unit Squares
---
# Packing Unit Squares

[Plain Markdown](plain.html) · [Combined example](combined.html)

[Squares](https://squaremath.org/) denotes by $s(n)$ the smallest side length of a
square that can contain $n$ unit squares with disjoint interiors.
Area gives the quick lower bound $s(n)\ge\sqrt n$. An upper bound takes an arrangement
and a way to check that every square fits and no pair overlaps.[^squares]

## Checking Two Squares

A unit square $Q_i$ has center $c_i$ and perpendicular unit side directions
$u_i=(\cos\theta_i,\sin\theta_i)$ and $v_i=(-\sin\theta_i,\cos\theta_i)$. For a unit
direction $\nu$, the projection of $Q_i$ onto $\nu$ is the interval
$[\nu\cdot c_i-r_i(\nu),\,\nu\cdot c_i+r_i(\nu)]$, where

$$ r_i(\nu)=\frac{1}{2}(|\nu\cdot u_i|+|\nu\cdot v_i|). $$

The radius formula follows by maximizing the projection over the four corners $c_i\pm
u_i/2\pm v_i/2$ with independent signs.
The separating-axis theorem says it suffices to try normals to the sides of either
square. For one choice of axis and order, the test is

$$ \begin{array}{rl} \nu\cdot c_i + r_i(\nu) &\le \nu\cdot c_j - r_j(\nu) \\
\nu\cdot(c_j-c_i) &\ge r_i(\nu)+r_j(\nu).
\end{array} $$

The two lines express the same inequality.
Equality permits the squares to touch.
Once the orientations and a separating axis and order for each pair are fixed, the
inequalities are linear in the centers.
A linear program can then minimize the container size subject to those choices and the
containment inequalities.

## An Exact Bound for 51 Squares

Ryan Xu’s arrangement uses orientations $0$ and $\pi/4$. The rotated side directions
have coefficients $\pm\sqrt 2/2$, so the certificate can check coordinates and
projections exactly in $\mathbb Q(\sqrt 2)$ using rational pairs $(a,b)$ for values
$a+b\sqrt 2$. The checked arrangement gives the upper bound[^certificate]

$$ \sqrt{51} \;\le\; s(51) \;\le\; \frac{16+5\sqrt{2}}{3}. $$

Choose **Source** to see the TeX for the inline expressions and the aligned display.
Choose **HTML** to inspect their MathML.

[^squares]: The projection argument is adapted from
    [Squares’ packing methods article](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/devtools/templates/packing-methods-article.md#choosing-a-separating-branch).

[^certificate]: [Squares’ certificate report](https://github.com/jlevy/squares/blob/c5775bae40085f67f4c30f8916b0d6e998c304ab/packing/resources/web/ry-xu-new-packings-2026-10-08/README.md#separate-undilated-n51-construction)
    gives the coordinates and replay scope.
    The checked claim is feasibility at that side length.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
