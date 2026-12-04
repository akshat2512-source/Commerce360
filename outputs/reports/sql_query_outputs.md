# Commerce360 – Executed SQL Query Outputs

## Query 1: What is the total revenue generated, total unique orders, units sold, and average order value?

|   total_revenue |   total_orders |   total_units_sold |   average_order_value |
|----------------:|---------------:|-------------------:|----------------------:|
|     2.04763e+07 |          40077 |        1.12051e+07 |                510.92 |

## Query 2: Which 10 products generate the highest revenue?

| StockCode   | product_description                |   total_revenue |   total_units_sold |   order_count |
|:------------|:-----------------------------------|----------------:|-------------------:|--------------:|
| M           | Manual                             |          339226 |               9629 |           784 |
| 22423       | REGENCY CAKESTAND 3 TIER           |          330590 |              26478 |          3918 |
| DOT         | DOTCOM POSTAGE                     |          309854 |               1415 |          1415 |
| 85123A      | WHITE HANGING HEART T-LIGHT HOLDER |          257725 |              94203 |          5365 |
| 85099B      | RED RETROSPOT JUMBO BAG            |          180569 |              96757 |          3989 |
| 23843       | PAPER CRAFT , LITTLE BIRDIE        |          168470 |              80995 |             1 |
| 47566       | PARTY BUNTING                      |          148318 |              28200 |          2674 |
| 84879       | ASSORTED COLOUR BIRD ORNAMENT      |          129324 |              80082 |          2807 |
| POST        | POSTAGE                            |          125682 |               5363 |          1851 |
| 22086       | PAPER CHAIN KIT 50'S CHRISTMAS     |          117760 |              35084 |          2018 |

## Query 3: Which countries contribute the most revenue (with order count and AOV)?

| Country         |    total_revenue |   total_orders |   total_units_sold |   average_order_value |   revenue_share_pct |
|:----------------|-----------------:|---------------:|-------------------:|----------------------:|--------------------:|
| United Kingdom  |      1.74102e+07 |          36535 |            9187753 |                476.53 |               85.03 |
| EIRE            | 658767           |            626 |             336329 |               1052.34 |                3.22 |
| Netherlands     | 554038           |            228 |             383879 |               2429.99 |                2.71 |
| Germany         | 425020           |            789 |             225154 |                538.68 |                2.08 |
| France          | 350456           |            622 |             271901 |                563.43 |                1.71 |
| Australia       | 169283           |             95 |             103759 |               1781.93 |                0.83 |
| Spain           | 108332           |            154 |              50307 |                703.46 |                0.53 |
| Switzerland     | 100686           |             93 |              52762 |               1082.64 |                0.49 |
| Sweden          |  91869.8         |            105 |              88633 |                874.95 |                0.45 |
| Denmark         |  68580.7         |             43 |             237471 |               1594.9  |                0.33 |
| Belgium         |  65387.8         |            149 |              34768 |                438.84 |                0.32 |
| Norway          |  56322.5         |             45 |              23621 |               1251.61 |                0.28 |
| Portugal        |  56283.5         |             95 |              27719 |                592.46 |                0.27 |
| Channel Islands |  44623.3         |             55 |              21396 |                811.33 |                0.22 |
| Japan           |  43023.9         |             33 |              31643 |               1303.75 |                0.21 |

## Query 4: What is the monthly revenue trend (including order count and units sold)?

| YearMonth   |   Year |   Month | MonthName   |   monthly_revenue |   monthly_orders |   monthly_units_sold |   monthly_aov |
|:------------|-------:|--------:|:------------|------------------:|-----------------:|---------------------:|--------------:|
| 2009-12     |   2009 |      12 | December    |  822484           |             1682 |               425461 |        488.99 |
| 2010-01     |   2010 |       1 | January     |  651155           |             1105 |               390672 |        589.28 |
| 2010-02     |   2010 |       2 | February    |  551505           |             1201 |               381879 |        459.2  |
| 2010-03     |   2010 |       3 | March       |  830915           |             1681 |               526026 |        494.3  |
| 2010-04     |   2010 |       4 | April       |  678875           |             1462 |               366705 |        464.35 |
| 2010-05     |   2010 |       5 | May         |  657706           |             1500 |               395868 |        438.47 |
| 2010-06     |   2010 |       6 | June        |  749537           |             1645 |               406820 |        455.65 |
| 2010-07     |   2010 |       7 | July        |  648810           |             1529 |               337895 |        424.34 |
| 2010-08     |   2010 |       8 | August      |  695252           |             1425 |               472380 |        487.9  |
| 2010-09     |   2010 |       9 | September   |  921697           |             1839 |               583864 |        501.19 |
| 2010-10     |   2010 |      10 | October     |       1.1619e+06  |             2301 |               619996 |        504.96 |
| 2010-11     |   2010 |      11 | November    |       1.46429e+06 |             2747 |               725161 |        533.05 |
| 2010-12     |   2010 |      12 | December    |  821453           |             1559 |               358019 |        526.91 |
| 2011-01     |   2011 |       1 | January     |  689812           |             1086 |               387099 |        635.19 |
| 2011-02     |   2011 |       2 | February    |  522546           |             1100 |               282934 |        475.04 |
| 2011-03     |   2011 |       3 | March       |  716215           |             1454 |               376599 |        492.58 |
| 2011-04     |   2011 |       4 | April       |  536968           |             1246 |               307953 |        430.95 |
| 2011-05     |   2011 |       5 | May         |  769297           |             1681 |               395001 |        457.64 |
| 2011-06     |   2011 |       6 | June        |  760547           |             1533 |               388511 |        496.12 |
| 2011-07     |   2011 |       7 | July        |  718076           |             1475 |               399693 |        486.83 |
| 2011-08     |   2011 |       8 | August      |  757841           |             1361 |               421020 |        556.83 |
| 2011-09     |   2011 |       9 | September   |       1.05644e+06 |             1837 |               569573 |        575.09 |
| 2011-10     |   2011 |      10 | October     |       1.15126e+06 |             2040 |               621029 |        564.34 |
| 2011-11     |   2011 |      11 | November    |       1.50387e+06 |             2769 |               751377 |        543.11 |
| 2011-12     |   2011 |      12 | December    |  637808           |              819 |               313613 |        778.76 |

## Query 5: Who are the top 10 customers by total spending (excluding unidentified guests)?

|   CustomerID | primary_country   |   total_orders |   total_units_sold |   total_spent |   avg_order_value |
|-------------:|:------------------|---------------:|-------------------:|--------------:|------------------:|
|        18102 | United Kingdom    |            145 |             181645 |        580987 |           4006.81 |
|        14646 | Netherlands       |            151 |             367193 |        528603 |           3500.68 |
|        14156 | EIRE              |            156 |             164325 |        313438 |           2009.22 |
|        14911 | EIRE              |            398 |             147972 |        291421 |            732.21 |
|        17450 | United Kingdom    |             51 |              83914 |        244784 |           4799.69 |
|        13694 | United Kingdom    |            143 |             188201 |        195641 |           1368.12 |
|        17511 | United Kingdom    |             60 |             117174 |        172133 |           2868.88 |
|        16446 | United Kingdom    |              2 |              80997 |        168472 |          84236.2  |
|        16684 | United Kingdom    |             55 |             104810 |        147143 |           2675.32 |
|        12415 | Australia         |             28 |              91447 |        144458 |           5159.23 |

## Query 6: What percentage of identified customers are repeat customers (2+ unique invoices)?

|   total_identified_customers |   repeat_customers |   one_time_customers |   repeat_customer_pct |
|-----------------------------:|-------------------:|---------------------:|----------------------:|
|                         5878 |               4255 |                 1623 |                 72.39 |

## Query 7: Which products contribute the most to total revenue (individual share and cumulative Pareto %)?

| StockCode   | product_description                 |   product_revenue |   revenue_share_pct |   cumulative_revenue_pct |
|:------------|:------------------------------------|------------------:|--------------------:|-------------------------:|
| M           | Manual                              |          339226   |                1.66 |                     1.66 |
| 22423       | REGENCY CAKESTAND 3 TIER            |          330590   |                1.61 |                     3.27 |
| DOT         | DOTCOM POSTAGE                      |          309854   |                1.51 |                     4.78 |
| 85123A      | WHITE HANGING HEART T-LIGHT HOLDER  |          257725   |                1.26 |                     6.04 |
| 85099B      | RED RETROSPOT JUMBO BAG             |          180569   |                0.88 |                     6.92 |
| 23843       | PAPER CRAFT , LITTLE BIRDIE         |          168470   |                0.82 |                     7.75 |
| 47566       | PARTY BUNTING                       |          148318   |                0.72 |                     8.47 |
| 84879       | ASSORTED COLOUR BIRD ORNAMENT       |          129324   |                0.63 |                     9.1  |
| POST        | POSTAGE                             |          125682   |                0.61 |                     9.72 |
| 22086       | PAPER CHAIN KIT 50'S CHRISTMAS      |          117760   |                0.58 |                    10.29 |
| 23166       | MEDIUM CERAMIC TOP STORAGE JAR      |           81700.9 |                0.4  |                    10.69 |
| 79321       | CHILLI LIGHTS                       |           80540.9 |                0.39 |                    11.08 |
| 22197       | SMALL POPCORN HOLDER                |           79520.2 |                0.39 |                    11.47 |
| 22386       | JUMBO BAG PINK WITH WHITE SPOTS     |           76324.6 |                0.37 |                    11.85 |
| 84347       | ROTATING SILVER ANGELS T-LIGHT HLDR |           71300.4 |                0.35 |                    12.19 |

## Query 8: Rank top 3 products within each major country (top 5 countries by revenue) using DENSE_RANK().

| Country        |   country_rank | StockCode   | product_description                |   product_revenue |   units_sold |
|:---------------|---------------:|:------------|:-----------------------------------|------------------:|-------------:|
| EIRE           |              1 | M           | Manual                             |           23859.8 |           28 |
| EIRE           |              2 | 22423       | REGENCY CAKESTAND 3 TIER           |           15497.2 |         1351 |
| EIRE           |              3 | C2          | CARRIAGE                           |            9855   |          199 |
| France         |              1 | POST        | POSTAGE                            |           24400   |         1304 |
| France         |              2 | M           | Manual                             |           14513.1 |            9 |
| France         |              3 | 23084       | RABBIT NIGHT LIGHT                 |            7277.2 |         4024 |
| Germany        |              1 | POST        | POSTAGE                            |           38529.2 |         2051 |
| Germany        |              2 | 22423       | REGENCY CAKESTAND 3 TIER           |           13548.9 |         1214 |
| Germany        |              3 | 22326       | ROUND SNACK BOXES SET OF4 WOODLAND |            7690.3 |         2698 |
| Netherlands    |              1 | 22326       | ROUND SNACK BOXES SET OF4 WOODLAND |           13315.1 |         5210 |
| Netherlands    |              2 | 85123A      | WHITE HANGING HEART T-LIGHT HOLDER |           10932.5 |         4270 |
| Netherlands    |              3 | 22630       | DOLLY GIRL LUNCH BOX               |           10797.9 |         6522 |
| United Kingdom |              1 | DOT         | DOTCOM POSTAGE                     |          309854   |         1415 |
| United Kingdom |              2 | 22423       | REGENCY CAKESTAND 3 TIER           |          277783   |        21854 |
| United Kingdom |              3 | M           | Manual                             |          244464   |         9528 |

## Query 9: Calculate month-over-month revenue growth percentage using LAG().

| YearMonth   |   monthly_revenue |   monthly_orders |   prev_month_revenue |   mom_growth_pct |
|:------------|------------------:|-----------------:|---------------------:|-----------------:|
| 2009-12     |  822484           |             1682 |        nan           |           nan    |
| 2010-01     |  651155           |             1105 |     822484           |           -20.83 |
| 2010-02     |  551505           |             1201 |     651155           |           -15.3  |
| 2010-03     |  830915           |             1681 |     551505           |            50.66 |
| 2010-04     |  678875           |             1462 |     830915           |           -18.3  |
| 2010-05     |  657706           |             1500 |     678875           |            -3.12 |
| 2010-06     |  749537           |             1645 |     657706           |            13.96 |
| 2010-07     |  648810           |             1529 |     749537           |           -13.44 |
| 2010-08     |  695252           |             1425 |     648810           |             7.16 |
| 2010-09     |  921697           |             1839 |     695252           |            32.57 |
| 2010-10     |       1.1619e+06  |             2301 |     921697           |            26.06 |
| 2010-11     |       1.46429e+06 |             2747 |          1.1619e+06  |            26.03 |
| 2010-12     |  821453           |             1559 |          1.46429e+06 |           -43.9  |
| 2011-01     |  689812           |             1086 |     821453           |           -16.03 |
| 2011-02     |  522546           |             1100 |     689812           |           -24.25 |
| 2011-03     |  716215           |             1454 |     522546           |            37.06 |
| 2011-04     |  536968           |             1246 |     716215           |           -25.03 |
| 2011-05     |  769297           |             1681 |     536968           |            43.27 |
| 2011-06     |  760547           |             1533 |     769297           |            -1.14 |
| 2011-07     |  718076           |             1475 |     760547           |            -5.58 |
| 2011-08     |  757841           |             1361 |     718076           |             5.54 |
| 2011-09     |       1.05644e+06 |             1837 |     757841           |            39.4  |
| 2011-10     |       1.15126e+06 |             2040 |          1.05644e+06 |             8.98 |
| 2011-11     |       1.50387e+06 |             2769 |          1.15126e+06 |            30.63 |
| 2011-12     |  637808           |              819 |          1.50387e+06 |           -57.59 |

## Query 10: Identify customers whose total spending is above the customer average (top 20 shown).

|   CustomerID | primary_country   |   order_count |   total_spent |   avg_customer_spend |   amount_above_avg |
|-------------:|:------------------|--------------:|--------------:|---------------------:|-------------------:|
|        18102 | United Kingdom    |           145 |      580987   |               2955.9 |           578031   |
|        14646 | Netherlands       |           151 |      528603   |               2955.9 |           525647   |
|        14156 | EIRE              |           156 |      313438   |               2955.9 |           310482   |
|        14911 | EIRE              |           398 |      291421   |               2955.9 |           288465   |
|        17450 | United Kingdom    |            51 |      244784   |               2955.9 |           241828   |
|        13694 | United Kingdom    |           143 |      195641   |               2955.9 |           192685   |
|        17511 | United Kingdom    |            60 |      172133   |               2955.9 |           169177   |
|        16446 | United Kingdom    |             2 |      168472   |               2955.9 |           165517   |
|        16684 | United Kingdom    |            55 |      147143   |               2955.9 |           144187   |
|        12415 | Australia         |            28 |      144458   |               2955.9 |           141502   |
|        15061 | United Kingdom    |           127 |      126389   |               2955.9 |           123433   |
|        16029 | United Kingdom    |           107 |      117764   |               2955.9 |           114808   |
|        17949 | United Kingdom    |           118 |      117314   |               2955.9 |           114358   |
|        15311 | United Kingdom    |           208 |      114966   |               2955.9 |           112011   |
|        13089 | United Kingdom    |           203 |      113417   |               2955.9 |           110461   |
|        12931 | United Kingdom    |            57 |       92347.3 |               2955.9 |            89391.4 |
|        14298 | United Kingdom    |            82 |       91194.5 |               2955.9 |            88238.6 |
|        15769 | United Kingdom    |            46 |       88612.5 |               2955.9 |            85656.6 |
|        12346 | United Kingdom    |            12 |       77556.5 |               2955.9 |            74600.6 |
|        13798 | United Kingdom    |           110 |       75428.9 |               2955.9 |            72473   |

## Query 11: International market Average Order Value (excluding United Kingdom, min 20 orders).

| Country         |   total_orders |   unique_customers |   total_revenue |   average_order_value |
|:----------------|---------------:|-------------------:|----------------:|----------------------:|
| Netherlands     |            228 |                 22 |       554038    |               2429.99 |
| Australia       |             95 |                 15 |       169283    |               1781.93 |
| Denmark         |             43 |                 12 |        68580.7  |               1594.9  |
| Japan           |             33 |                 10 |        43023.9  |               1303.75 |
| Norway          |             45 |                 13 |        56322.5  |               1251.61 |
| Switzerland     |             93 |                 22 |       100686    |               1082.64 |
| EIRE            |            626 |                  5 |       658767    |               1052.34 |
| Sweden          |            105 |                 19 |        91869.8  |                874.95 |
| Channel Islands |             55 |                 13 |        44623.3  |                811.33 |
| Spain           |            154 |                 41 |       108332    |                703.46 |
| Cyprus          |             37 |                 11 |        24850    |                671.62 |
| Portugal        |             95 |                 24 |        56283.5  |                592.46 |
| France          |            622 |                 95 |       350456    |                563.43 |
| Germany         |            789 |                107 |       425020    |                538.68 |
| Finland         |             57 |                 14 |        29925.5  |                525.01 |
| Austria         |             45 |                 13 |        23613    |                524.73 |
| Italy           |             65 |                 17 |        32108.2  |                493.97 |
| Unspecified     |             24 |                  6 |        10927.2  |                455.3  |
| Belgium         |            149 |                 29 |        65387.8  |                438.84 |
| USA             |             20 |                  9 |         8366.86 |                418.34 |
| Poland          |             28 |                  6 |        10654.3  |                380.51 |

## Query 12: Cancelled orders summary by top 10 countries.

| Country         |   cancelled_invoices |   cancelled_line_items |   gross_cancelled_value |
|:----------------|---------------------:|-----------------------:|------------------------:|
| United Kingdom  |                 7315 |                  16291 |             1.26621e+06 |
| Germany         |                  306 |                    899 |         13060.5         |
| EIRE            |                  180 |                    508 |         48813.5         |
| France          |                  124 |                    385 |         28722.7         |
| Belgium         |                   34 |                     54 |          2178.93        |
| Spain           |                   34 |                     91 |         17319           |
| Switzerland     |                   30 |                     52 |          1282.53        |
| Portugal        |                   29 |                     58 |          4879.85        |
| Italy           |                   27 |                     65 |          1854.07        |
| Channel Islands |                   24 |                     95 |          3543.15        |

