| stratégie                 |   P_blank |   p95 |   taux de back-up (IO) |   stockage max | Pareto   |
|:--------------------------|----------:|------:|-----------------------:|---------------:|:---------|
| sans back-up              |  0.09695  | 6.837 |                 0      |           0    | True     |
| retry p=0.1               |  0.09259  | 6.863 |                 0.1001 |           3.61 | True     |
| retry p=0.25              |  0.08524  | 6.905 |                 0.25   |           6.14 | True     |
| retry p=0.5               |  0.06994  | 7.012 |                 0.4998 |          11.02 | True     |
| retry p=0.75              |  0.04706  | 7.242 |                 0.7498 |          18.72 | True     |
| retry p=0.9               |  0.02492  | 7.653 |                 0.8997 |          29.75 | True     |
| retry p=1.0               |  0        | 8.612 |                 1      |          45.87 | False    |
| overflow p=0.1            |  0.09488  | 6.851 |                 0.1001 |           2.93 | True     |
| overflow p=0.25           |  0.09081  | 6.87  |                 0.25   |           4.89 | True     |
| overflow p=0.5            |  0.08097  | 6.921 |                 0.4998 |           8.93 | True     |
| overflow p=0.75           |  0.06099  | 7.034 |                 0.7498 |          16.09 | True     |
| overflow p=0.9            |  0.03519  | 7.253 |                 0.8997 |          26.69 | True     |
| overflow p=1.0            |  0        | 7.971 |                 1      |          45.92 | False    |
| overflow p=1 stockage=5   |  0.03944  | 7.119 |                 1      |           5    | True     |
| overflow p=1 stockage=20  |  0.004874 | 7.583 |                 1      |          20    | True     |
| overflow p=1 stockage=100 |  0        | 7.971 |                 1      |          45.92 | False    |
| retry p=1 délai=0.05      |  0        | 8.394 |                 1      |          45.99 | False    |
| retry p=1 délai=2.0       |  0        | 9.987 |                 1      |          47.69 | False    |
| overflow p=1 sans coût IO |  0        | 7.918 |                 1      |          45.91 | True     |
