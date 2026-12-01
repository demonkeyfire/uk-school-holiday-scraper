
# -------------------------------------------- Overview --------------------------------------------

# Coordinate the execution of individual authority scrapers and combine their outputs into a single
# DataFrame, while retaining a record of successful and failed scraper runs.



# --------------------------------------------- Imports ----------------------------------------------

import pandas as pd

from scrapers.authorities.src001_aberdeenshire                          import scrape_aberdeenshire
from scrapers.authorities.src002_bath_north_east_somerset               import scrape_bath_north_east_somerset
from scrapers.authorities.src003_central_bedfordshire                   import scrape_central_bedfordshire
from scrapers.authorities.src004_birmingham                             import scrape_birmingham
from scrapers.authorities.src005_bournemouth_christchurch_poole         import scrape_bournemouth_christchurch_poole
from scrapers.authorities.src006_bradford                               import scrape_bradford
from scrapers.authorities.src007_bristol                                import scrape_bristol
from scrapers.authorities.src008_buckinghamshire                        import scrape_buckinghamshire
from scrapers.authorities.src009_cambridgeshire                         import scrape_cambridgeshire
from scrapers.authorities.src010_cardiff                                import scrape_cardiff
from scrapers.authorities.src011_cheshire_west_and_chester              import scrape_cheshire_west_and_chester
from scrapers.authorities.src012_cornwall                               import scrape_cornwall
# from scrapers.authorities.src013_coventry                               import scrape_coventry
# from scrapers.authorities.src014_croydon                                import scrape_croydon
# from scrapers.authorities.src015_derby                                  import scrape_derby
# from scrapers.authorities.src016_derbyshire                             import scrape_derbyshire
from scrapers.authorities.src017_devon                                  import scrape_devon
# from scrapers.authorities.src018_doncaster                              import scrape_doncaster
# from scrapers.authorities.src019_dorset                                 import scrape_dorset
from scrapers.authorities.src020_dudley                                 import scrape_dudley
from scrapers.authorities.src021_dundee                                 import scrape_dundee
# from scrapers.authorities.src022_east_dunbartonshire                    import scrape_east_dunbartonshire
# from scrapers.authorities.src023_east_lothian                           import scrape_east_lothian
# from scrapers.authorities.src024_east_renfrewshire                      import scrape_east_renfrewshire
# from scrapers.authorities.src025_east_riding_of_yorkshire               import scrape_east_riding_of_yorkshire
# from scrapers.authorities.src026_east_sussex                            import scrape_east_sussex
from scrapers.authorities.src027_edinburgh                              import scrape_edinburgh
# from scrapers.authorities.src028_enfield                                import scrape_enfield
# from scrapers.authorities.src029_essex                                  import scrape_essex
from scrapers.authorities.src030_falkirk                                import scrape_falkirk
# from scrapers.authorities.src031_fife                                   import scrape_fife
# from scrapers.authorities.src032_gateshead                              import scrape_gateshead
# from scrapers.authorities.src033_glasgow                                import scrape_glasgow
# from scrapers.authorities.src034_gloucestershire                        import scrape_gloucestershire
# from scrapers.authorities.src035_halton                                 import scrape_halton
# from scrapers.authorities.src036_hampshire                              import scrape_hampshire
# from scrapers.authorities.src037_havering                               import scrape_havering
# from scrapers.authorities.src038_hertfordshire                          import scrape_hertfordshire
# from scrapers.authorities.src039_inverclyde                             import scrape_inverclyde
# from scrapers.authorities.src040_kent                                   import scrape_kent
from scrapers.authorities.src041_kirklees                               import scrape_kirklees
from scrapers.authorities.src042_knowsley                               import scrape_knowsley
from scrapers.authorities.src043_lancashire                             import scrape_lancashire
from scrapers.authorities.src044_leeds                                  import scrape_leeds
# from scrapers.authorities.src045_leicestershire                         import scrape_leicestershire
from scrapers.authorities.src046_lincolnshire                           import scrape_lincolnshire
from scrapers.authorities.src047_liverpool                              import scrape_liverpool
# from scrapers.authorities.src048_manchester                             import scrape_manchester
# from scrapers.authorities.src049_midlothian                             import scrape_midlothian
# from scrapers.authorities.src050_newcastle                              import scrape_newcastle
# from scrapers.authorities.src051_norfolk                                import scrape_norfolk
# from scrapers.authorities.src052_north_ayrshire                         import scrape_north_ayrshire
from scrapers.authorities.src053_north_lanarkshire                      import scrape_north_lanarkshire
from scrapers.authorities.src054_north_northamptonshire                 import scrape_north_northamptonshire
# from scrapers.authorities.src055_north_somerset                         import scrape_north_somerset
# from scrapers.authorities.src056_north_tyneside                         import scrape_north_tyneside
# from scrapers.authorities.src057_north_yorkshire                        import scrape_north_yorkshire
from scrapers.authorities.src058_northern_ireland                       import scrape_northern_ireland
# from scrapers.authorities.src059_northumberland                         import scrape_northumberland
# from scrapers.authorities.src060_nottingham                             import scrape_nottingham
# from scrapers.authorities.src061_nottinghamshire                        import scrape_nottinghamshire
# from scrapers.authorities.src062_perth_and_kinross                      import scrape_perth_and_kinross
# from scrapers.authorities.src063_portsmouth                             import scrape_portsmouth
from scrapers.authorities.src064_redbridge                              import scrape_redbridge
from scrapers.authorities.src065_renfrewshire                           import scrape_renfrewshire
from scrapers.authorities.src066_rhondda_cynon_taf                      import scrape_rhondda_cynon_taf
from scrapers.authorities.src067_rotherham                              import scrape_rotherham
from scrapers.authorities.src068_salford                                import scrape_salford
from scrapers.authorities.src069_sandwell                               import scrape_sandwell
from scrapers.authorities.src070_scottish_borders                       import scrape_scottish_borders
from scrapers.authorities.src071_sefton                                 import scrape_sefton
# from scrapers.authorities.src072_sheffield                              import scrape_sheffield
# from scrapers.authorities.src073_solihull                               import scrape_solihull
# from scrapers.authorities.src074_somerset                               import scrape_somerset
# from scrapers.authorities.src075_south_ayrshire                         import scrape_south_ayrshire
# from scrapers.authorities.src076_south_gloucestershire                  import scrape_south_gloucestershire
# from scrapers.authorities.src077_south_lanarkshire                      import scrape_south_lanarkshire
# from scrapers.authorities.src078_south_tyneside                         import scrape_south_tyneside
# from scrapers.authorities.src079_southampton                            import scrape_southampton
# from scrapers.authorities.src080_st_helens                              import scrape_st_helens
# from scrapers.authorities.src081_staffordshire                          import scrape_staffordshire
# from scrapers.authorities.src082_stockport                              import scrape_stockport
# from scrapers.authorities.src083_stockton_on_tees                       import scrape_stockton_on_tees
# from scrapers.authorities.src084_sunderland                             import scrape_sunderland
# from scrapers.authorities.src085_swansea                                import scrape_swansea
# from scrapers.authorities.src086_wakefield                              import scrape_wakefield
# from scrapers.authorities.src087_walsall                                import scrape_walsall
# from scrapers.authorities.src088_waltham_forest                         import scrape_waltham_forest
# from scrapers.authorities.src089_warrington                             import scrape_warrington
# from scrapers.authorities.src090_warwickshire                           import scrape_warwickshire
# from scrapers.authorities.src091_west_dunbartonshire                    import scrape_west_dunbartonshire
# from scrapers.authorities.src092_west_lothian                           import scrape_west_lothian
# from scrapers.authorities.src093_west_sussex                            import scrape_west_sussex
# from scrapers.authorities.src094_wigan                                  import scrape_wigan
# from scrapers.authorities.src095_wiltshire                              import scrape_wiltshire
# from scrapers.authorities.src096_wirral                                 import scrape_wirral
# from scrapers.authorities.src097_worcestershire                         import scrape_worcestershire
# from scrapers.authorities.src098_york                                   import scrape_york
# from scrapers.authorities.src099_aberdeen_city                          import scrape_aberdeen_city
# from scrapers.authorities.src100_angus                                  import scrape_angus
# from scrapers.authorities.src101_argyll_and_bute                        import scrape_argyll_and_bute
# from scrapers.authorities.src102_barking_and_dagenham                   import scrape_barking_and_dagenham
# from scrapers.authorities.src103_barnet                                 import scrape_barnet
# from scrapers.authorities.src104_barnsley                               import scrape_barnsley
# from scrapers.authorities.src105_bedford                                import scrape_bedford
# from scrapers.authorities.src106_bexley                                 import scrape_bexley
# from scrapers.authorities.src107_blackburn_with_darwen                  import scrape_blackburn_with_darwen
# from scrapers.authorities.src108_blackpool                              import scrape_blackpool
# from scrapers.authorities.src109_blaenau_gwent                          import scrape_blaenau_gwent
# from scrapers.authorities.src110_bolton                                 import scrape_bolton
# from scrapers.authorities.src111_bracknell_forest                       import scrape_bracknell_forest
# from scrapers.authorities.src112_brent                                  import scrape_brent
# from scrapers.authorities.src113_bridgend                               import scrape_bridgend
# from scrapers.authorities.src114_brighton_and_hove                      import scrape_brighton_and_hove
# from scrapers.authorities.src115_bromley                                import scrape_bromley
# from scrapers.authorities.src116_bury                                   import scrape_bury
# from scrapers.authorities.src117_caerphilly                             import scrape_caerphilly
# from scrapers.authorities.src118_calderdale                             import scrape_calderdale
# from scrapers.authorities.src119_camden                                 import scrape_camden
# from scrapers.authorities.src120_carmarthenshire                        import scrape_carmarthenshire
# from scrapers.authorities.src121_ceredigion                             import scrape_ceredigion
# from scrapers.authorities.src122_cheshire_east                          import scrape_cheshire_east
# from scrapers.authorities.src123_city_of_london                         import scrape_city_of_london
# from scrapers.authorities.src124_clackmannanshire                       import scrape_clackmannanshire
# from scrapers.authorities.src125_conwy                                  import scrape_conwy
# from scrapers.authorities.src126_county_durham                          import scrape_county_durham
# from scrapers.authorities.src127_cumberland                             import scrape_cumberland
# from scrapers.authorities.src128_darlington                             import scrape_darlington
# from scrapers.authorities.src129_denbighshire                           import scrape_denbighshire
# from scrapers.authorities.src130_dumfries_and_galloway                  import scrape_dumfries_and_galloway
# from scrapers.authorities.src131_ealing                                 import scrape_ealing
# from scrapers.authorities.src132_east_ayrshire                          import scrape_east_ayrshire
# from scrapers.authorities.src133_flintshire                             import scrape_flintshire
# from scrapers.authorities.src134_greenwich                              import scrape_greenwich
# from scrapers.authorities.src135_gwynedd                                import scrape_gwynedd
# from scrapers.authorities.src136_hackney                                import scrape_hackney
# from scrapers.authorities.src137_hammersmith_and_fulham                 import scrape_hammersmith_and_fulham
# from scrapers.authorities.src138_haringey                               import scrape_haringey
# from scrapers.authorities.src139_harrow                                 import scrape_harrow
# from scrapers.authorities.src140_hartlepool                             import scrape_hartlepool
# from scrapers.authorities.src141_herefordshire_county_of                import scrape_herefordshire_county_of
# from scrapers.authorities.src142_highland                               import scrape_highland
# from scrapers.authorities.src143_hillingdon                             import scrape_hillingdon
# from scrapers.authorities.src144_hounslow                               import scrape_hounslow
# from scrapers.authorities.src145_isle_of_anglesey                       import scrape_isle_of_anglesey
# from scrapers.authorities.src146_isle_of_wight                          import scrape_isle_of_wight
# from scrapers.authorities.src147_isles_of_scilly                        import scrape_isles_of_scilly
# from scrapers.authorities.src148_islington                              import scrape_islington
# from scrapers.authorities.src149_kensington_and_chelsea                 import scrape_kensington_and_chelsea
# from scrapers.authorities.src150_kingston_upon_hull_city_of             import scrape_kingston_upon_hull_city_of
# from scrapers.authorities.src151_kingston_upon_thames                   import scrape_kingston_upon_thames
# from scrapers.authorities.src152_lambeth                                import scrape_lambeth
# from scrapers.authorities.src153_leicester                              import scrape_leicester
# from scrapers.authorities.src154_lewisham                               import scrape_lewisham
# from scrapers.authorities.src155_luton                                  import scrape_luton
# from scrapers.authorities.src156_medway                                 import scrape_medway
# from scrapers.authorities.src157_merthyr_tydfil                         import scrape_merthyr_tydfil
# from scrapers.authorities.src158_merton                                 import scrape_merton
# from scrapers.authorities.src159_middlesbrough                          import scrape_middlesbrough
# from scrapers.authorities.src160_milton_keynes                          import scrape_milton_keynes
# from scrapers.authorities.src161_monmouthshire                          import scrape_monmouthshire
# from scrapers.authorities.src162_moray                                  import scrape_moray
# from scrapers.authorities.src163_na_h_eileanan_siar                     import scrape_na_h_eileanan_siar
# from scrapers.authorities.src164_neath_port_talbot                      import scrape_neath_port_talbot
# from scrapers.authorities.src165_newham                                 import scrape_newham
# from scrapers.authorities.src166_newport                                import scrape_newport
# from scrapers.authorities.src167_north_east_lincolnshire                import scrape_north_east_lincolnshire
# from scrapers.authorities.src168_north_lincolnshire                     import scrape_north_lincolnshire
# from scrapers.authorities.src169_oldham                                 import scrape_oldham
# from scrapers.authorities.src170_orkney_islands                         import scrape_orkney_islands
# from scrapers.authorities.src171_oxfordshire                            import scrape_oxfordshire
# from scrapers.authorities.src172_pembrokeshire                          import scrape_pembrokeshire
# from scrapers.authorities.src173_peterborough                           import scrape_peterborough
# from scrapers.authorities.src174_plymouth                               import scrape_plymouth
# from scrapers.authorities.src175_powys                                  import scrape_powys
# from scrapers.authorities.src176_reading                                import scrape_reading
# from scrapers.authorities.src177_redcar_and_cleveland                   import scrape_redcar_and_cleveland
# from scrapers.authorities.src178_richmond_upon_thames                   import scrape_richmond_upon_thames
# from scrapers.authorities.src179_rochdale                               import scrape_rochdale
# from scrapers.authorities.src180_rutland                                import scrape_rutland
# from scrapers.authorities.src181_shetland_islands                       import scrape_shetland_islands
# from scrapers.authorities.src182_shropshire                             import scrape_shropshire
# from scrapers.authorities.src183_slough                                 import scrape_slough
# from scrapers.authorities.src184_southend_on_sea                        import scrape_southend_on_sea
# from scrapers.authorities.src185_southwark                              import scrape_southwark
# from scrapers.authorities.src186_stirling                               import scrape_stirling
# from scrapers.authorities.src187_stoke_on_trent                         import scrape_stoke_on_trent
# from scrapers.authorities.src188_suffolk                                import scrape_suffolk
# from scrapers.authorities.src189_surrey                                 import scrape_surrey
# from scrapers.authorities.src190_sutton                                 import scrape_sutton
# from scrapers.authorities.src191_swindon                                import scrape_swindon
# from scrapers.authorities.src192_tameside                               import scrape_tameside
# from scrapers.authorities.src193_telford_and_wrekin                     import scrape_telford_and_wrekin
# from scrapers.authorities.src194_thurrock                               import scrape_thurrock
# from scrapers.authorities.src195_torbay                                 import scrape_torbay
# from scrapers.authorities.src196_torfaen                                import scrape_torfaen
# from scrapers.authorities.src197_tower_hamlets                          import scrape_tower_hamlets
# from scrapers.authorities.src198_trafford                               import scrape_trafford
# from scrapers.authorities.src199_vale_of_glamorgan                      import scrape_vale_of_glamorgan
# from scrapers.authorities.src200_wandsworth                             import scrape_wandsworth
# from scrapers.authorities.src201_west_berkshire                         import scrape_west_berkshire
# from scrapers.authorities.src202_west_northamptonshire                  import scrape_west_northamptonshire
# from scrapers.authorities.src203_westminster                            import scrape_westminster
# from scrapers.authorities.src204_westmorland_and_furness                import scrape_westmorland_and_furness
# from scrapers.authorities.src205_windsor_and_maidenhead                 import scrape_windsor_and_maidenhead
# from scrapers.authorities.src206_wokingham                              import scrape_wokingham
# from scrapers.authorities.src207_wolverhampton                          import scrape_wolverhampton
# from scrapers.authorities.src208_wrexham                                import scrape_wrexham
from scrapers.authorities.src209_wales                                  import scrape_wales

from scrapers.source_config                                     import SourceBlockedError, SourceNoDataError, get_source_url


# --------------------------------------------- Input ----------------------------------------------

# Register the available authority scrapers using their SOURCE_ID as the key.
SCRAPERS = {"SRC001": scrape_aberdeenshire
           ,"SRC002": scrape_bath_north_east_somerset
           ,"SRC003": scrape_central_bedfordshire
           ,"SRC004": scrape_birmingham
           ,"SRC005": scrape_bournemouth_christchurch_poole
           ,"SRC006": scrape_bradford
           ,"SRC007": scrape_bristol
           ,"SRC008": scrape_buckinghamshire
           ,"SRC009": scrape_cambridgeshire
           ,"SRC010": scrape_cardiff
           ,"SRC011": scrape_cheshire_west_and_chester
           ,"SRC012": scrape_cornwall
           # ,"SRC013": scrape_coventry
           # ,"SRC014": scrape_croydon
           # ,"SRC015": scrape_derby
           # ,"SRC016": scrape_derbyshire
           ,"SRC017": scrape_devon
           # ,"SRC018": scrape_doncaster
           # ,"SRC019": scrape_dorset
           ,"SRC020": scrape_dudley
           ,"SRC021": scrape_dundee
           # ,"SRC022": scrape_east_dunbartonshire
           # ,"SRC023": scrape_east_lothian
           # ,"SRC024": scrape_east_renfrewshire
           # ,"SRC025": scrape_east_riding_of_yorkshire
           # ,"SRC026": scrape_east_sussex
           ,"SRC027": scrape_edinburgh
           # ,"SRC028": scrape_enfield
           # ,"SRC029": scrape_essex
           ,"SRC030": scrape_falkirk
           # ,"SRC031": scrape_fife
           # ,"SRC032": scrape_gateshead
           # ,"SRC033": scrape_glasgow
           # ,"SRC034": scrape_gloucestershire
           # ,"SRC035": scrape_halton
           # ,"SRC036": scrape_hampshire
           # ,"SRC037": scrape_havering
           # ,"SRC038": scrape_hertfordshire
           # ,"SRC039": scrape_inverclyde
           # ,"SRC040": scrape_kent
           ,"SRC041": scrape_kirklees
           ,"SRC042": scrape_knowsley
           ,"SRC043": scrape_lancashire
           ,"SRC044": scrape_leeds
           # ,"SRC045": scrape_leicestershire
           ,"SRC046": scrape_lincolnshire
           ,"SRC047": scrape_liverpool
           # ,"SRC048": scrape_manchester
           # ,"SRC049": scrape_midlothian
           # ,"SRC050": scrape_newcastle
           # ,"SRC051": scrape_norfolk
           # ,"SRC052": scrape_north_ayrshire
           ,"SRC053": scrape_north_lanarkshire
           ,"SRC054": scrape_north_northamptonshire
           # ,"SRC055": scrape_north_somerset
           # ,"SRC056": scrape_north_tyneside
           # ,"SRC057": scrape_north_yorkshire
           ,"SRC058": scrape_northern_ireland
           # ,"SRC059": scrape_northumberland
           # ,"SRC060": scrape_nottingham
           # ,"SRC061": scrape_nottinghamshire
           # ,"SRC062": scrape_perth_and_kinross
           # ,"SRC063": scrape_portsmouth
           ,"SRC064": scrape_redbridge
           ,"SRC065": scrape_renfrewshire
           ,"SRC066": scrape_rhondda_cynon_taf
           ,"SRC067": scrape_rotherham
           ,"SRC068": scrape_salford
           ,"SRC069": scrape_sandwell
           ,"SRC070": scrape_scottish_borders
           ,"SRC071": scrape_sefton
           # ,"SRC072": scrape_sheffield
           # ,"SRC073": scrape_solihull
           # ,"SRC074": scrape_somerset
           # ,"SRC075": scrape_south_ayrshire
           # ,"SRC076": scrape_south_gloucestershire
           # ,"SRC077": scrape_south_lanarkshire
           # ,"SRC078": scrape_south_tyneside
           # ,"SRC079": scrape_southampton
           # ,"SRC080": scrape_st_helens
           # ,"SRC081": scrape_staffordshire
           # ,"SRC082": scrape_stockport
           # ,"SRC083": scrape_stockton_on_tees
           # ,"SRC084": scrape_sunderland
           # ,"SRC085": scrape_swansea
           # ,"SRC086": scrape_wakefield
           # ,"SRC087": scrape_walsall
           # ,"SRC088": scrape_waltham_forest
           # ,"SRC089": scrape_warrington
           # ,"SRC090": scrape_warwickshire
           # ,"SRC091": scrape_west_dunbartonshire
           # ,"SRC092": scrape_west_lothian
           # ,"SRC093": scrape_west_sussex
           # ,"SRC094": scrape_wigan
           # ,"SRC095": scrape_wiltshire
           # ,"SRC096": scrape_wirral
           # ,"SRC097": scrape_worcestershire
           # ,"SRC098": scrape_york
           # ,"SRC099": scrape_aberdeen_city
           # ,"SRC100": scrape_angus
           # ,"SRC101": scrape_argyll_and_bute
           # ,"SRC102": scrape_barking_and_dagenham
           # ,"SRC103": scrape_barnet
           # ,"SRC104": scrape_barnsley
           # ,"SRC105": scrape_bedford
           # ,"SRC106": scrape_bexley
           # ,"SRC107": scrape_blackburn_with_darwen
           # ,"SRC108": scrape_blackpool
           # ,"SRC109": scrape_blaenau_gwent
           # ,"SRC110": scrape_bolton
           # ,"SRC111": scrape_bracknell_forest
           # ,"SRC112": scrape_brent
           # ,"SRC113": scrape_bridgend
           # ,"SRC114": scrape_brighton_and_hove
           # ,"SRC115": scrape_bromley
           # ,"SRC116": scrape_bury
           # ,"SRC117": scrape_caerphilly
           # ,"SRC118": scrape_calderdale
           # ,"SRC119": scrape_camden
           # ,"SRC120": scrape_carmarthenshire
           # ,"SRC121": scrape_ceredigion
           # ,"SRC122": scrape_cheshire_east
           # ,"SRC123": scrape_city_of_london
           # ,"SRC124": scrape_clackmannanshire
           # ,"SRC125": scrape_conwy
           # ,"SRC126": scrape_county_durham
           # ,"SRC127": scrape_cumberland
           # ,"SRC128": scrape_darlington
           # ,"SRC129": scrape_denbighshire
           # ,"SRC130": scrape_dumfries_and_galloway
           # ,"SRC131": scrape_ealing
           # ,"SRC132": scrape_east_ayrshire
           # ,"SRC133": scrape_flintshire
           # ,"SRC134": scrape_greenwich
           # ,"SRC135": scrape_gwynedd
           # ,"SRC136": scrape_hackney
           # ,"SRC137": scrape_hammersmith_and_fulham
           # ,"SRC138": scrape_haringey
           # ,"SRC139": scrape_harrow
           # ,"SRC140": scrape_hartlepool
           # ,"SRC141": scrape_herefordshire_county_of
           # ,"SRC142": scrape_highland
           # ,"SRC143": scrape_hillingdon
           # ,"SRC144": scrape_hounslow
           # ,"SRC145": scrape_isle_of_anglesey
           # ,"SRC146": scrape_isle_of_wight
           # ,"SRC147": scrape_isles_of_scilly
           # ,"SRC148": scrape_islington
           # ,"SRC149": scrape_kensington_and_chelsea
           # ,"SRC150": scrape_kingston_upon_hull_city_of
           # ,"SRC151": scrape_kingston_upon_thames
           # ,"SRC152": scrape_lambeth
           # ,"SRC153": scrape_leicester
           # ,"SRC154": scrape_lewisham
           # ,"SRC155": scrape_luton
           # ,"SRC156": scrape_medway
           # ,"SRC157": scrape_merthyr_tydfil
           # ,"SRC158": scrape_merton
           # ,"SRC159": scrape_middlesbrough
           # ,"SRC160": scrape_milton_keynes
           # ,"SRC161": scrape_monmouthshire
           # ,"SRC162": scrape_moray
           # ,"SRC163": scrape_na_h_eileanan_siar
           # ,"SRC164": scrape_neath_port_talbot
           # ,"SRC165": scrape_newham
           # ,"SRC166": scrape_newport
           # ,"SRC167": scrape_north_east_lincolnshire
           # ,"SRC168": scrape_north_lincolnshire
           # ,"SRC169": scrape_oldham
           # ,"SRC170": scrape_orkney_islands
           # ,"SRC171": scrape_oxfordshire
           # ,"SRC172": scrape_pembrokeshire
           # ,"SRC173": scrape_peterborough
           # ,"SRC174": scrape_plymouth
           # ,"SRC175": scrape_powys
           # ,"SRC176": scrape_reading
           # ,"SRC177": scrape_redcar_and_cleveland
           # ,"SRC178": scrape_richmond_upon_thames
           # ,"SRC179": scrape_rochdale
           # ,"SRC180": scrape_rutland
           # ,"SRC181": scrape_shetland_islands
           # ,"SRC182": scrape_shropshire
           # ,"SRC183": scrape_slough
           # ,"SRC184": scrape_southend_on_sea
           # ,"SRC185": scrape_southwark
           # ,"SRC186": scrape_stirling
           # ,"SRC187": scrape_stoke_on_trent
           # ,"SRC188": scrape_suffolk
           # ,"SRC189": scrape_surrey
           # ,"SRC190": scrape_sutton
           # ,"SRC191": scrape_swindon
           # ,"SRC192": scrape_tameside
           # ,"SRC193": scrape_telford_and_wrekin
           # ,"SRC194": scrape_thurrock
           # ,"SRC195": scrape_torbay
           # ,"SRC196": scrape_torfaen
           # ,"SRC197": scrape_tower_hamlets
           # ,"SRC198": scrape_trafford
           # ,"SRC199": scrape_vale_of_glamorgan
           # ,"SRC200": scrape_wandsworth
           # ,"SRC201": scrape_west_berkshire
           # ,"SRC202": scrape_west_northamptonshire
           # ,"SRC203": scrape_westminster
           # ,"SRC204": scrape_westmorland_and_furness
           # ,"SRC205": scrape_windsor_and_maidenhead
           # ,"SRC206": scrape_wokingham
           # ,"SRC207": scrape_wolverhampton
           # ,"SRC208": scrape_wrexham
           ,"SRC209": scrape_wales}

# Define the columns returned by the authority scrapers.
OUTPUT_COLUMNS = ["SOURCE_ID"
                 ,"ACADEMIC_YEAR"
                 ,"AUTHORITY"
                 ,"EVENT_NAME"
                 ,"RAW_DATE_TEXT"
                 ,"DATE_SCRAPED"]



# ------------------------------------------- Main Code --------------------------------------------

# Execute the selected authority scrapers and combine their outputs into a single DataFrame.
def run_scrapers(source_ids = None):

    """
    Run the registered authority scrapers and combine their outputs.

    Parameters
    ----------
    source_ids : list, optional
        SOURCE_ID values identifying the scrapers to execute. If omitted, all registered scrapers
        are executed.

    Returns
    -------
    tuple
        A combined DataFrame and a summary DataFrame containing the outcome of each scraper,
        broken down by academic year.
    """

    # Default to running all registered scrapers when no source IDs are supplied.
    if source_ids is None:
        source_ids = list(SCRAPERS.keys())

    records = []
    results = []

    # Execute each selected scraper independently so one failure does not stop the remaining runs.
    for source_id in source_ids:

        if source_id not in SCRAPERS:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "NOT REGISTERED",
                "RECORDS": 0,
                "ERROR": "No scraper registered for this SOURCE_ID"
            })
            continue

        try:
            get_source_url(source_id)
            data = SCRAPERS[source_id]()

            # Retain the returned data, including empty DataFrames.
            records.append(data)

            # Create one summary row for each academic year returned by the scraper.
            if not data.empty and "ACADEMIC_YEAR" in data.columns:

                year_summary = (
                    data.groupby("ACADEMIC_YEAR", dropna=False)
                        .size()
                        .reset_index(name="RECORDS")
                )

                for _, row in year_summary.iterrows():
                    results.append({
                        "SOURCE_ID": source_id,
                        "ACADEMIC_YEAR": row["ACADEMIC_YEAR"],
                        "STATUS": "SUCCESS",
                        "RECORDS": int(row["RECORDS"]),
                        "ERROR": None
                    })

            else:
                results.append({
                    "SOURCE_ID": source_id,
                    "ACADEMIC_YEAR": None,
                    "STATUS": "NO_DATA",
                    "RECORDS": 0,
                    "ERROR": "Scraper returned no records"
                })

        except SourceBlockedError as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "BLOCKED",
                "RECORDS": 0,
                "ERROR": str(error)
            })

        except SourceNoDataError as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "NO_DATA",
                "RECORDS": 0,
                "ERROR": str(error)
            })

        except Exception as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "FAILED",
                "RECORDS": 0,
                "ERROR": str(error)
            })

    # Combine successful scraper outputs into a single DataFrame.
    if records:
        combined = pd.concat(records, ignore_index=True)
    else:
        combined = pd.DataFrame(columns=OUTPUT_COLUMNS)

    # Build the academic-year summary.
    summary = pd.DataFrame.from_records(results)

    # Sort by SOURCE_ID and academic year.
    if not summary.empty:
        summary = summary.sort_values(
            ["SOURCE_ID", "ACADEMIC_YEAR"],
            na_position="last"
        ).reset_index(drop=True)

    return combined, summary