:- dynamic triple/3.
:- multifile triple/3.

% individuals
triple(villager_andi, rdf_type, villager).
triple(villager_budi, rdf_type, villager).
triple(villager_citra, rdf_type, villager).
triple(villager_deni, rdf_type, villager).

triple(player_eka, rdf_type, player).
triple(player_fajar, rdf_type, player).
triple(player_gita, rdf_type, player).

% villager professions
triple(librarian_profession_1, rdf_type, librarian_profession).
triple(farmer_profession_1, rdf_type, farmer_profession).

triple(villager_andi, hasProfession, librarian_profession_1).
triple(villager_budi, hasProfession, farmer_profession_1).

% trading levels
triple(villager_andi, tradingLevel, 4).
triple(villager_budi, tradingLevel, 2).
triple(villager_citra, tradingLevel, 5).
triple(villager_deni, tradingLevel, 1).

% trade offers
triple(book_offer_1, rdf_type, book_trade_offer).
triple(book_offer_2, rdf_type, book_trade_offer).
triple(food_offer_1, rdf_type, trade_offer).

triple(villager_andi, offersTrade, book_offer_1).
triple(villager_andi, offersTrade, book_offer_2).
triple(villager_budi, offersTrade, food_offer_1).

% permits n status
triple(permit_1, rdf_type, valid_permit).
triple(permit_2, rdf_type, valid_permit).

triple(villager_andi, hasPermit, permit_1).
triple(villager_citra, hasPermit, permit_2).

triple(villager_deni, status, suspended).

% facts from non-owl rules
% R15
triple(permit_1, registeredIn, permit_registry).

% R16
triple(player_fajar, inventory_balance, 5).

% R17
triple(tx_1, player, player_gita).
triple(tx_1, date, date(2026, 11, 4)).
triple(tx_2, player, player_gita).
triple(tx_2, date, date(2026, 11, 2)).
triple(tx_3, player, player_gita).
triple(tx_3, date, date(2026, 11, 2)).
triple(tx_4, player, player_gita).
triple(tx_4, date, date(2026, 11, 3)).
triple(tx_5, player, player_gita).
triple(tx_5, date, date(2026, 11, 3)).
