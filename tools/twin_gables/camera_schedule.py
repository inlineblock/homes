"""Human-eye tour cameras and explicit inspection views for the compact home."""
from compact_design import VIEWS as BASE_VIEWS, WIDTH, DEPTH

VIEWS = dict(BASE_VIEWS)
VIEWS.update({
    '09-rear-terrace': ((WIDTH+12, DEPTH+25, 10), (32, DEPTH-6, 7), 36),
    '10-roof-site': ((-20, -25, 78), (32, 23, 0), 45),
    '11-east-primary': ((47, 12, 5.5), (58, 6, 6), 24),
    '12-east-bath': ((58.5, 18, 5.5), (59, 24, 4), 20),
    '14-bath-detail': ((5.4, 22, 5.5), (3.8, 25, 3.3), 26),
    '16-library-wall': ((52, 46, 5.5), (49.5, 35.3, 5), 26),
    '17-wc-detail': ((9, 21.5, 5.1), (9, 25.8, 2.5), 21),
    '18-office-guest': ((18.4, 28.8, 5.5), (10.5, 30.5, 4.5), 22),
    '20-entry': ((32, 2, 5.5), (32, 15, 5.5), 22),
    '21-gable-shades-closed': ((17, 12, 5.5), (12.5, 0, 10), 22),
    '22-roof-section': ((32, -36, 13), (32, 14, 8), 36),
    '23-crawl-access': ((-10, DEPTH-5, -1), (1, DEPTH-12, -2.5), 24),
    '24-east-dressing': ((48.75, 15, 5.5), (48.75, 22, 4), 20),
})
