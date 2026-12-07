HEADERS = {
    'nasdaqlisted': ('Symbol', 'Security Name', 'Market Category', 'Test Issue', 'Financial Status', 'Round Lot Size', 'ETF', 'NextShares'),
    'otherlisted': ('ACT Symbol', 'Security Name', 'Exchange', 'CQS Symbol', 'ETF', 'Round Lot Size', 'Test Issue', 'NASDAQ Symbol'),
    'nasdaqtraded': ('Nasdaq Traded', 'Symbol', 'Security Name', 'Listing Exchange', 'Market Category', 'ETF', 'Round Lot Size', 'Test Issue', 'Financial Status', 'CQS Symbol', 'NASDAQ Symbol', 'NextShares'),
}
PRIMARY = {'nasdaqlisted': 'Symbol', 'otherlisted': 'ACT Symbol', 'nasdaqtraded': 'Symbol'}
CODES = {
    'nasdaqlisted': [('Market Category', ('Q', 'G', 'S')), ('Test Issue', ('Y', 'N')), ('Financial Status', ('D', 'E', 'Q', 'N', 'G', 'H', 'J', 'K')), ('ETF', ('Y', 'N')), ('NextShares', ('Y', 'N'))],
    'otherlisted': [('Exchange', ('A', 'N', 'P', 'Z', 'V')), ('ETF', ('Y', 'N')), ('Test Issue', ('Y', 'N'))],
    'nasdaqtraded': [('Nasdaq Traded', ('Y', 'N')), ('Listing Exchange', ('Q', 'A', 'N', 'P', 'Z', 'V')), ('Market Category', ('Q', 'G', 'S', ' ', '')), ('ETF', ('Y', 'N')), ('Test Issue', ('Y', 'N')), ('Financial Status', ('D', 'E', 'Q', 'N', 'G', 'H', 'J', 'K', '')), ('NextShares', ('Y', 'N'))],
}
ACT = ('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.$', 'A-Z 0-9 . $')
CQS = ('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.', 'A-Z a-z 0-9 .')
NASDAQ = ('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-+=^', 'A-Z 0-9 . - + = ^')
SYMBOLS = {'nasdaqlisted': [('Symbol', ACT)], 'otherlisted': [('ACT Symbol', ACT), ('CQS Symbol', CQS), ('NASDAQ Symbol', NASDAQ)], 'nasdaqtraded': [('Symbol', ACT), ('CQS Symbol', CQS), ('NASDAQ Symbol', NASDAQ)]}
MAX_SYMBOL = 14
CROSS_FIELDS = ('Listing Exchange', 'Security Name', 'Market Category', 'ETF', 'Round Lot Size', 'Test Issue', 'Financial Status', 'CQS Symbol', 'NASDAQ Symbol')
