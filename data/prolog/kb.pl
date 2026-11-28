:- dynamic triple/3.
:- multifile triple/3.
:- discontiguous aturan/3.

% konstanta

batas_level_berpengalaman(4).     % R7
batas_bonus_mingguan(5).          % R17
registri_izin(permit_registry).   % R15
kuantitas_pembelian(buku, 3).     % R16, CQ10
harga_satuan(buku, 2).            % R16

% kelas yang dikenal
kelas(living_entity).
kelas(villager).
kelas(profession).
kelas(librarian_profession).
kelas(farmer_profession).
kelas(job_site_block).
kelas(lectern).
kelas(trade_offer).
kelas(book_trade_offer).
kelas(item).
kelas(book).
kelas(currency).
kelas(emerald).
kelas(player).
kelas(permit).
kelas(valid_permit).
kelas(transaction).
kelas(community_transaction).
kelas(valid_transaction).
kelas(inventory).
kelas(inventory_item).
kelas(weekly_bonus).
kelas(weekly_period).
kelas(market).
kelas(community_market).
kelas(trader).
kelas(librarian_worker).
kelas(farmer_worker).
kelas(experienced_trader).
kelas(multi_offer_trader).
kelas(offered_by_andi).
kelas(book_trader).
kelas(elite_book_trader).
kelas(licensed_trader).
kelas(suspended_trader).
kelas(authorized_transaction).
kelas(transaction_rejected).
kelas(can_purchase_books).
kelas(bonus_eligible_player).

% subclass yang ga ada nomor aturannya
subkelas(valid_permit, permit).
subkelas(book, item).
subkelas(emerald, currency).
subkelas(community_market, market).
subkelas(community_transaction, transaction).
subkelas(valid_transaction, transaction).
subkelas(bonus_eligible_player, player).
subkelas(book_trade_offer, trade_offer).
subkelas(librarian_worker, trader).
subkelas(farmer_worker, trader).
subkelas(experienced_trader, trader).
subkelas(multi_offer_trader, trader).
subkelas(book_trader, trader).
subkelas(suspended_trader, trader).
subkelas(licensed_trader, trader).

% tipe diambil dari domain properti, kayak di OWL
ciri_villager(hasProfession).
ciri_villager(tradingLevel).
ciri_villager(offersTrade).
ciri_villager(hasSnapshot).
ciri_player(usesPermit).
ciri_player(hasInventory).
ciri_player(inventory_balance).
ciri_player(hasTransaction).
ciri_player(earnsBonus).

% adalah(X, K): X masuk kelas K
adalah(X, K) :-
    triple(X, rdf_type, K).
adalah(X, K) :-
    adalah_tersirat(X, K).

adalah_tersirat(X, K) :-
    subkelas(Sub, K),
    adalah(X, Sub).
adalah_tersirat(X, villager) :-
    ciri_villager(P),
    triple(X, P, _),
    \+ triple(X, rdf_type, villager).
% range offeredBy itu villager
adalah_tersirat(X, villager) :-
    triple(_, offeredBy, X),
    \+ triple(X, rdf_type, villager).
adalah_tersirat(X, player) :-
    ciri_player(P),
    triple(X, P, _),
    \+ triple(X, rdf_type, player).

% aturan domain

% R1: villager itu entitas hidup
aturan(r1, living_entity(X), adalah(X, villager)).

% R2, R3: profesi
aturan(r2, profession(X), triple(X, rdf_type, librarian_profession)).
aturan(r3, profession(X), triple(X, rdf_type, farmer_profession)).

% R4: lectern itu job site block
aturan(r4, job_site_block(X), triple(X, rdf_type, lectern)).

% R5: librarian worker
% R10 dicek duluan
aturan(r5, librarian_worker(V),
       ( adalah(V, villager),
         tidak_petani(V),
         triple(V, hasProfession, P),
         triple(P, rdf_type, librarian_profession) )).

% R6: farmer worker, mirip R5
aturan(r6, farmer_worker(V),
       ( adalah(V, villager),
         tidak_pustakawan(V),
         triple(V, hasProfession, P),
         triple(P, rdf_type, farmer_profession) )).

% R10: librarian sama farmer ga boleh barengan
aturan(r10, tidak_petani(V),
       \+ ( triple(V, hasProfession, P),
            triple(P, rdf_type, farmer_profession) )).
aturan(r10, tidak_pustakawan(V),
       \+ ( triple(V, hasProfession, P),
            triple(P, rdf_type, librarian_profession) )).

% R7: level minimal 4
aturan(r7, experienced_trader(V),
       ( adalah(V, villager),
         triple(V, tradingLevel, L),
         batas_level_berpengalaman(B),
         L >= B )).

% R9: offersTrade kebalikan offeredBy
aturan(r9, menawarkan(V, O), triple(V, offersTrade, O)).
aturan(r9, menawarkan(V, O), triple(O, offeredBy, V)).
aturan(r9, ditawarkan_oleh(O, V), menawarkan(V, O)).
% CQ5
aturan(r9, offered_by_andi(O), ditawarkan_oleh(O, villager_andi)).

% R8: minimal 2 offer beda
aturan(r8, multi_offer_trader(V),
       ( adalah(V, villager),
         menawarkan(V, O1),
         menawarkan(V, O2),
         O1 \== O2 )).

% R11: villager yang jual buku
aturan(r11, book_trader(V),
       ( adalah(V, villager),
         menawarkan(V, O),
         triple(O, rdf_type, book_trade_offer) )).

% R12
aturan(r12, elite_book_trader(V),
       ( librarian_worker(V),
         book_trader(V),
         experienced_trader(V) )).

% R14: yang suspended ga bisa licensed
aturan(r14, suspended_trader(V), triple(V, status, suspended)).
aturan(r14, tidak_ditangguhkan(V), \+ suspended_trader(V)).

% R13: licensed trader, yang suspended dicek duluan
aturan(r13, licensed_trader(V),
       ( adalah(V, villager),
         tidak_ditangguhkan(V),
         memiliki_izin(V, P),
         triple(P, rdf_type, valid_permit) )).
aturan(r13, memiliki_izin(V, P), triple(V, hasPermit, P)).
aturan(r13, memiliki_izin(V, P), triple(V, hasValidPermit, P)).

% R15: transaksi ditolak kalo ga ada izin valid
aturan(r15, izin_valid_tercatat(P),
       ( triple(P, usesPermit, Izin),
         triple(Izin, rdf_type, valid_permit),
         triple(Izin, registeredIn, R),
         registri_izin(R) )).
aturan(r15, transaction_rejected(P),
       ( adalah(P, player),
         daftar_izin_lengkap,
         \+ izin_valid_tercatat(P) )).
aturan(r15, authorized_transaction(P),
       ( adalah(P, player),
         \+ transaction_rejected(P) )).

daftar_izin_lengkap :-
    registri_izin(R),
    \+ triple(R, registryIsComplete, false).

% R16: saldo harus cukup
aturan(r16, dapat_membeli(P, Item, Q),
       ( triple(P, inventory_balance, Saldo),
         harga_satuan(Item, Harga),
         Total is Q * Harga,
         Saldo >= Total )).
aturan(r16, can_purchase_books(P),
       ( adalah(P, player),
         kuantitas_pembelian(buku, Q),
         dapat_membeli(P, buku, Q) )).

% R17: minimal 5 transaksi valid per minggu
aturan(r17, bonus_eligible_player(P),
       ( minggu_pemain(P, W),
         jumlah_transaksi_valid(P, W, N),
         batas_bonus_mingguan(B),
         N >= B )).

% default transaksi valid
transaksi_valid(Tx) :-
    \+ triple(Tx, transactionIsValid, false).

% minggu ISO, misal '2026-W45'
minggu_iso(date(Y, M, D), Minggu) :-
    date_time_stamp(date(Y, M, D, 12, 0, 0, 0, 'UTC', -), Stamp),
    stamp_date_time(Stamp, DT, 'UTC'),
    format_time(atom(Minggu), '%G-W%V', DT).

transaksi_minggu(P, W, Tx) :-
    triple(Tx, player, P),
    transaksi_valid(Tx),
    triple(Tx, date, Tgl),
    minggu_iso(Tgl, W).

% minggu yang ada transaksinya
minggu_pemain(P, W) :-
    (   nonvar(P)
    ->  true
    ;   setof(P0, Tx^triple(Tx, player, P0), Ps),
        member(P, Ps)
    ),
    findall(W0, transaksi_minggu(P, W0, _), Ws0),
    sort(Ws0, Ws),
    member(W, Ws).

jumlah_transaksi_valid(P, W, N) :-
    findall(Tx, transaksi_minggu(P, W, Tx), Txs0),
    sort(Txs0, Txs),
    length(Txs, N).

kedalaman_maks(40).

solve(G, B) :-
    kedalaman_maks(D),
    solve(G, B, D).

solve(G, _, D) :-
    ( var(G) ; D =< 0 ),
    !,
    fail.
solve(true, fakta(true), _) :- !.
solve(\+ G, tidak(G), D) :-
    !,
    \+ terbukti(G, D).
solve(triple(S, P, O), fakta(triple(S, P, O)), _) :-
    !,
    triple(S, P, O).

solve(adalah(X, K), fakta(triple(X, rdf_type, K)), _) :-
    triple(X, rdf_type, K).
solve(adalah(X, K), fakta(adalah(X, K)), _) :-
    !,
    adalah_tersirat(X, K).
solve(G, bukti(Id, G, Subs), D) :-
    tujuan_aturan(G),
    D1 is D - 1,
    aturan(Id, G, Body),
    solve_body(Body, Subs, D1).

solve(G, fakta(triple(I, rdf_type, K)), _) :-
    G =.. [K, I],
    kelas(K),
    triple(I, rdf_type, K).
solve(G, fakta(G), _) :-
    \+ tujuan_aturan(G),
    panggil(G).

solve_body(true, [], _) :- !.
solve_body((A, B), Subs, D) :-
    !,
    solve_body(A, S1, D),
    solve_body(B, S2, D),
    append(S1, S2, Subs).
solve_body(G, [P], D) :-
    solve(G, P, D).

terbukti(G, D) :-
    once(solve_body(G, _, D)).

tujuan_aturan(G) :-
    callable(G),
    \+ G = (_, _),
    \+ G = (\+ _),
    \+ \+ aturan(_, G, _).

panggil(G) :-
    callable(G),
    catch(call(G), error(_, _), fail).

% interface

tujuan_kelas(I, K, G) :-
    var(K),
    !,
    kelas(K),
    tujuan_kelas(I, K, G).
tujuan_kelas(I, K, G) :-
    atom(K),
    (   kelas_berturan(K)
    ->  G =.. [K, I]
    ;   G = adalah(I, K)
    ).

kelas_berturan(K) :-
    aturan(_, H, _),
    functor(H, K, 1),
    !.

classify(I, K) :-
    tujuan_kelas(I, K, G),
    (   ground(I-K)
    ->  once(solve(G, _))
    ;   solve(G, _)
    ).

explain(classify(I, K), Bukti) :-
    tujuan_kelas(I, K, G),
    solve(G, Bukti).

% why_not/2: goal pertama yang gagal di tiap aturan
why_not(classify(I, K), Alasan) :-
    tujuan_kelas(I, K, G),
    alasan_klasifikasi(G, Alasan).

alasan_klasifikasi(G, Alasan) :-
    (   kedalaman_maks(D), terbukti(G, D)
    ->  Alasan = []
    ;   alasan_tujuan(G, 6, Alasan)
    ).

alasan_tujuan(G, Dalam, Daftar) :-
    (   tujuan_aturan(G)
    ->  findall(Id-F, titik_aturan(G, Id, F, _), Pasang),
        findall(A,
                ( member(Id-F, Pasang),
                  alasan_turunan(Id, F, Dalam, A) ),
                Lists),
        append(Lists, Rata),
        list_to_set(Rata, Daftar)
    ;   Daftar = [gagal(tidak_ada_aturan, G)]
    ).

alasan_turunan(Id, F, Dalam, [gagal(Id, F)|Anak]) :-
    (   Dalam > 0,
        tujuan_aturan(F)
    ->  Dalam1 is Dalam - 1,
        alasan_tujuan(F, Dalam1, Anak)
    ;   Anak = []
    ).

% titik_aturan: goal paling dalam yang gagal
titik_aturan(G, Id, F, BodyInst) :-
    titik_klausa(G, Id, Max, L),
    once(member(Max-(F-BodyInst), L)).

titik_aturan_semua(G, Id, F, BodyInst) :-
    titik_klausa(G, Id, Max, L),
    member(Max-(F-BodyInst), L).

titik_klausa(G, Id, Max, L) :-
    copy_term(G, G1),
    aturan(Id, G1, Body),
    body_list(Body, Gs),
    findall(N-(F0-Body), titik_gagal(Gs, 0, N, F0), L),
    L \== [],
    aggregate_all(max(N), member(N-_, L), Max).

body_list(true, []) :- !.
body_list((A, B), L) :-
    !,
    body_list(A, LA),
    body_list(B, LB),
    append(LA, LB, L).
body_list(G, [G]).

titik_gagal([G|Gs], N0, N, F) :-
    kedalaman_maks(D),
    (   \+ terbukti(G, D)
    ->  N = N0,
        lapor_gagal(G, D, F)
    ;   solve(G, _, D),
        N1 is N0 + 1,
        titik_gagal(Gs, N1, N, F)
    ).

lapor_gagal(\+ X, D, F) :-
    !,
    ignore(terbukti(X, D)),
    F = (\+ X).
lapor_gagal(G, _, G).

% bonus 1: why_not/3

why_not(classify(I, K), Alasan, Saran) :-
    tujuan_kelas(I, K, G),
    alasan_klasifikasi(G, Alasan),
    (   Alasan == []
    ->  Saran = []
    ;   saran_minimal(G, Saran)
    ).

saran_minimal(G, Plan) :-
    between(1, 3, Maks),
    cari_saran(G, Maks, [], Plan),
    !.
saran_minimal(_, []).

cari_saran(G, Maks, Edits, Plan) :-
    dalam_perubahan(Edits, status_node(G, Edits, Maks, Status)),
    (   Status == sukses
    ->  Edits \== [],
        Plan = Edits
    ;   Status = kandidat(Cs),
        member(C, Cs),
        \+ memberchk(C, Edits),
        append(Edits, [C], Edits2),
        cari_saran(G, Maks, Edits2, Plan)
    ).

status_node(G, Edits, Maks, Status) :-
    kedalaman_maks(D),
    (   terbukti(G, D)
    ->  Status = sukses
    ;   length(Edits, N),
        N < Maks
    ->  kandidat_node(G, Edits, Cs),
        Status = kandidat(Cs)
    ;   Status = kandidat([])
    ).

dalam_perubahan(Edits, Goal) :-
    findall(triple(S, P, O), triple(S, P, O), Snap),
    setup_call_cleanup(
        maplist(terapkan, Edits),
        once(Goal),
        pulihkan(Snap)).

pulihkan(Snap) :-
    retractall(triple(_, _, _)),
    forall(member(T, Snap), assertz(T)).

terapkan(tambah(T)) :-
    \+ T,
    assertz(T).
terapkan(hapus(T)) :-
    retract(T),
    !.
terapkan(ubah(Lama, Baru)) :-
    retract(Lama),
    !,
    assertz(Baru).
terapkan(tambah_transaksi(P, W, K, Tgl)) :-
    forall(between(1, K, I),
           (   format(atom(Tx), 'tx_baru_~w_~w_~d', [P, W, I]),
               assertz(triple(Tx, player, P)),
               assertz(triple(Tx, date, Tgl)) )).

kandidat_node(G, Edits, Cs) :-
    findall(C, ( daun(G, 6, F, B), kandidat(F, B, Edits, C) ), Cs0),
    list_to_set(Cs0, Cs1),
    findall(Biaya-C, ( member(C, Cs1), biaya(C, Biaya) ), Pasang),
    keysort(Pasang, Urut),
    pairs_values(Urut, Cs).

biaya(tambah_transaksi(_, _, K, _), K) :- !.
biaya(_, 1).

daun(G, Dalam, F, B) :-
    tujuan_aturan(G),
    titik_aturan_semua(G, _, F0, B0),
    (   Dalam > 0,
        F0 \= (\+ _),
        tujuan_aturan(F0)
    ->  Dalam1 is Dalam - 1,
        (   daun(F0, Dalam1, F, B)
        *-> true
        ;   F = F0, B = B0
        )
    ;   F = F0, B = B0
    ).

kandidat(triple(S, P, O), B, Edits, tambah(triple(S, P, O1))) :-
    ground(S),
    ground(P),
    nilai_objek(O, B, Edits, O1).
kandidat(F, B, _, C) :-
    F =.. [Op, A, Batas],
    number(A),
    number(Batas),
    nilai_baru(Op, Batas, NB),
    body_list(B, Gs),
    member(Gg, Gs),
    edit_angka(Gg, A, NB, C).
% R8: tambah offer lain
kandidat(A \== B, Badan, Edits, tambah(triple(V, offersTrade, Baru))) :-
    A == B,
    body_list(Badan, Gs),
    member(menawarkan(V, O), Gs),
    O == B,
    ground(V),
    length(Edits, N),
    N1 is N + 1,
    atom_concat(baru_, N1, Baru).
% \+ X gagal: hapus fakta pendukung X
kandidat(\+ X, _, Edits, C) :-
    kedalaman_maks(D),
    once(solve_body(X, Bukti, D)),
    (   daun_triple(Bukti, T),
        C = hapus(T)
    ;   daun_tidak(Bukti, G2),
        daun(G2, 6, F2, B2),
        kandidat(F2, B2, Edits, C)
    ).

nilai_objek(O, _, _, O) :-
    ground(O),
    !.
nilai_objek(O, B, _, Nilai) :-
    body_list(B, Gs),
    member(Gg, Gs),
    Gg \= triple(_, _, _),
    Gg \= (\+ _),
    term_variables(Gg, Vs),
    member(V, Vs),
    V == O,
    kedalaman_maks(D),
    copy_term(O-Gg, O2-G2),
    solve(G2, _, D),
    ground(O2),
    Nilai = O2.
nilai_objek(O, _, Edits, Baru) :-
    var(O),
    length(Edits, N),
    N1 is N + 1,
    atom_concat(baru_, N1, Baru).

nilai_baru(>=, B, B).
nilai_baru(>, B, NB) :- NB is B + 1.
nilai_baru(=<, B, B).
nilai_baru(<, B, NB) :- NB is B - 1.
nilai_baru(=:=, B, B).

edit_angka(triple(S, P, A0), A, NB, ubah(triple(S, P, A), triple(S, P, NB))) :-
    ground(S),
    A0 == A.
edit_angka(jumlah_transaksi_valid(Pl, W, N0), A, NB, tambah_transaksi(Pl, W, K, Tgl)) :-
    N0 == A,
    K is NB - A,
    K > 0,
    transaksi_minggu(Pl, W, Tx),
    triple(Tx, date, Tgl),
    !.

daun_triple(fakta(triple(S, P, O)), triple(S, P, O)).
daun_triple(bukti(_, _, Subs), T) :-
    member(Sub, Subs),
    daun_triple(Sub, T).
daun_triple(Subs, T) :-
    is_list(Subs),
    member(Sub, Subs),
    daun_triple(Sub, T).

daun_tidak(tidak(G), G) :-
    G \= (_, _).
daun_tidak(bukti(_, _, Subs), G) :-
    member(Sub, Subs),
    daun_tidak(Sub, G).
daun_tidak(Subs, G) :-
    is_list(Subs),
    member(Sub, Subs),
    daun_tidak(Sub, G).

% bonus 2: penjelasan bahasa alami
% narasi/3, narasi_gagal/3, jelaskan/2

jelaskan(classify(I, K), Level) :-
    (   explain(classify(I, K), Bukti)
    ->  format("Ya. ", []),
        narasi(Bukti, Level, Teks),
        format("~w~n", [Teks])
    ;   why_not(classify(I, K), Alasan, Saran),
        narasi_gagal(I, K, Alasan, Level, Teks),
        format("~w~n", [Teks]),
        narasi_saran(I, K, Saran, Teks2),
        format("~w~n", [Teks2])
    ).

narasi(Bukti, awam, Teks) :-
    !,
    baris_awam(Bukti, Baris),
    atomic_list_concat(Baris, '\n', Teks).
narasi(Bukti, pakar, Teks) :-
    baris_pakar(Bukti, 0, Baris),
    atomic_list_concat(Baris, '\n', Teks).

% awam
baris_awam(bukti(_, G, Subs), [Judul|Rinci]) :-
    teks(G, T),
    format(atom(Judul), '~w.', [T]),
    exclude(sepele, Subs, Penting),
    (   Penting == []
    ->  Rinci = []
    ;   findall(L, ( member(S, Penting), butir_awam(S, L) ), Butir),
        Rinci = ['Alasannya:'|Butir]
    ).
baris_awam(fakta(G), [Baris]) :-
    teks(G, T),
    format(atom(Baris), '~w (tercatat sebagai fakta).', [T]).
baris_awam(tidak(G), [Baris]) :-
    teks(\+ G, T),
    format(atom(Baris), '~w.', [T]).

butir_awam(bukti(_, G, Subs), L) :-
    !,
    teks(G, T),
    exclude(sepele, Subs, Penting),
    (   Penting == []
    ->  format(atom(L), '  - ~w', [T])
    ;   maplist(teks_bukti, Penting, Ts),
        atomic_list_concat(Ts, '; ', Alasan),
        format(atom(L), '  - ~w, karena ~w', [T, Alasan])
    ).
butir_awam(S, L) :-
    teks_bukti(S, T),
    format(atom(L), '  - ~w', [T]).

teks_bukti(bukti(_, G, _), T) :- teks(G, T).
teks_bukti(fakta(G), T) :- teks(G, T).
teks_bukti(tidak(G), T) :- teks(\+ G, T).

sepele(fakta(triple(_, rdf_type, _))).
sepele(fakta(adalah(_, _))).
sepele(fakta(batas_level_berpengalaman(_))).
sepele(fakta(batas_bonus_mingguan(_))).
sepele(fakta(kuantitas_pembelian(_, _))).
sepele(fakta(registri_izin(_))).
sepele(fakta(harga_satuan(_, _))).

% pakar
baris_pakar(bukti(Id, G, Subs), Dalam, [Baris|Anak]) :-
    teks(G, T),
    spasi(Dalam, Pad),
    format(atom(Baris), '~w[~w] ~w', [Pad, Id, T]),
    Dalam1 is Dalam + 1,
    findall(Bs, ( member(S, Subs), baris_pakar(S, Dalam1, Bs) ), Ls),
    append(Ls, Anak).
baris_pakar(fakta(G), Dalam, [Baris]) :-
    teks(G, T),
    spasi(Dalam, Pad),
    format(atom(Baris), '~wfakta: ~w', [Pad, T]).
baris_pakar(tidak(G), Dalam, [Baris]) :-
    teks(\+ G, T),
    spasi(Dalam, Pad),
    format(atom(Baris), '~w~w', [Pad, T]).

spasi(N, Pad) :-
    N2 is N * 2,
    length(Cs, N2),
    maplist(=(32), Cs),
    atom_codes(Pad, Cs).

narasi_gagal(I, K, Alasan, Level, Teks) :-
    format(atom(Judul), 'Tidak. ~w tidak termasuk ~w.', [I, K]),
    (   Alasan == []
    ->  Teks = Judul
    ;   findall(B, ( member(gagal(Id, F), Alasan),
                     butir_gagal(Level, Id, F, B) ), Butir),
        atomic_list_concat([Judul, 'Penyebab:'|Butir], '\n', Teks)
    ).

butir_gagal(awam, tidak_ada_aturan, F, B) :-
    !,
    teks(F, T),
    format(atom(B), '  - tidak ada fakta atau aturan yang menyatakan: ~w', [T]).
butir_gagal(awam, _, F, B) :-
    teks_gagal(F, T),
    format(atom(B), '  - ~w', [T]).
butir_gagal(pakar, Id, F, B) :-
    teks_gagal(F, T),
    format(atom(B), '  - [~w] ~w', [Id, T]).

narasi_saran(_, _, [], 'Tidak ditemukan perubahan fakta sederhana yang membuatnya berhasil.') :- !.
narasi_saran(I, K, Saran, Teks) :-
    maplist(teks_edit, Saran, Ts),
    atomic_list_concat(Ts, ', lalu ', Aksi),
    (   sub_atom(Aksi, _, _, _, 'baru_')
    ->  Cat = ' (baru_N = individu baru yang perlu dibuat)'
    ;   Cat = ''
    ),
    format(atom(Teks), 'Saran: jika ~w, maka ~w akan termasuk ~w.~w', [Aksi, I, K, Cat]).

teks_edit(tambah(T), Teks) :-
    teks(T, K),
    format(atom(Teks), 'fakta ditambahkan (~w)', [K]).
teks_edit(hapus(T), Teks) :-
    teks(T, K),
    format(atom(Teks), 'fakta dihapus (~w)', [K]).
teks_edit(ubah(triple(S, P, Lama), triple(S, P, Baru)), Teks) :-
    format(atom(Teks), '~w pada ~w diubah dari ~w menjadi ~w', [P, S, Lama, Baru]).
teks_edit(tambah_transaksi(P, W, K, _), Teks) :-
    format(atom(Teks), '~w mendapat tambahan ~d transaksi valid pada minggu ~w', [P, K, W]).

teks_gagal(F, T) :-
    copy_term(F, F1),
    term_variables(F1, Vs),
    maplist(=('_'), Vs),
    teks_gagal_(F1, T).

teks_gagal_(\+ X, T) :-
    !,
    teks(X, TX),
    format(atom(T), 'syarat "tidak boleh ada: ~w" gagal karena hal itu ternyata benar', [TX]).
teks_gagal_(triple(S, P, O), T) :-
    !,
    teks(triple(S, P, O), TX),
    format(atom(T), 'tidak ada fakta bahwa ~w', [TX]).
teks_gagal_(F, T) :-
    F =.. [Op|_],
    memberchk(Op, [>=, >, =<, <, =:=, =\=, ==, \==, \=]),
    !,
    teks(F, TX),
    format(atom(T), 'syarat ~w tidak terpenuhi', [TX]).
teks_gagal_(F, T) :-
    teks(F, TX),
    format(atom(T), 'syarat "~w" tidak terpenuhi', [TX]).

% template
f(Fmt, Args, T) :- format(atom(T), Fmt, Args).

dua(N, S) :- N < 10, !, f('0~d', [N], S).
dua(N, S) :- f('~d', [N], S).

tgl(date(Y, M, D), T) :- !, dua(M, MM), dua(D, DD), f('~d-~w-~w', [Y, MM, DD], T).
tgl(X, X).

teks(X, T) :- var(X), !, f('~w', [X], T).
teks((A, B), T) :- !, teks(A, TA), teks(B, TB), f('~w dan ~w', [TA, TB], T).
teks(\+ G, T) :-
    !,
    copy_term(G, G1),
    numbervars(G1, 0, _),
    teks(G1, TG),
    f('tidak benar bahwa ~w', [TG], T).
teks(triple(S, hasProfession, O), T) :- !, f('~w berprofesi ~w', [S, O], T).
teks(triple(S, rdf_type, K), T) :- !, f('~w adalah sebuah ~w', [S, K], T).
teks(triple(S, tradingLevel, L), T) :- !, f('level perdagangan ~w adalah ~w', [S, L], T).
teks(triple(S, offersTrade, O), T) :- !, f('~w menawarkan ~w', [S, O], T).
teks(triple(O, offeredBy, V), T) :- !, f('~w ditawarkan oleh ~w', [O, V], T).
teks(triple(S, status, V), T) :- !, f('status ~w adalah ~w', [S, V], T).
teks(triple(S, hasPermit, O), T) :- !, f('~w memegang izin ~w', [S, O], T).
teks(triple(S, hasValidPermit, O), T) :- !, f('~w memegang izin valid ~w', [S, O], T).
teks(triple(S, usesPermit, O), T) :- !, f('~w memakai izin ~w', [S, O], T).
teks(triple(S, registeredIn, O), T) :- !, f('izin ~w tercatat di ~w', [S, O], T).
teks(triple(S, inventory_balance, N), T) :- !, f('saldo emerald ~w adalah ~w', [S, N], T).
teks(triple(S, player, P), T) :- !, f('transaksi ~w dilakukan oleh ~w', [S, P], T).
teks(triple(S, date, D), T) :- !, tgl(D, TD), f('transaksi ~w terjadi pada ~w', [S, TD], T).
teks(triple(S, transactionIsValid, V), T) :- !, f('transaksi ~w bernilai valid = ~w', [S, V], T).
teks(triple(S, P, O), T) :- !, f('~w ~w ~w', [S, P, O], T).
teks(A >= B, T) :- !, f('~w lebih besar atau sama dengan ~w', [A, B], T).
teks(A > B, T) :- !, f('~w lebih besar dari ~w', [A, B], T).
teks(A =< B, T) :- !, f('~w kurang dari atau sama dengan ~w', [A, B], T).
teks(A < B, T) :- !, f('~w kurang dari ~w', [A, B], T).
teks(A =:= B, T) :- !, f('~w sama dengan ~w', [A, B], T).
teks(A \== B, T) :- !, f('~w dan ~w adalah dua hal yang berbeda', [A, B], T).
teks(X is E, T) :- !, f('~w dihitung dari ~w', [X, E], T).
teks(adalah(X, K), T) :- !, f('~w adalah sebuah ~w', [X, K], T).
teks(living_entity(X), T) :- !, f('~w adalah entitas hidup', [X], T).
teks(profession(X), T) :- !, f('~w adalah sebuah profesi', [X], T).
teks(job_site_block(X), T) :- !, f('~w adalah blok tempat kerja', [X], T).
teks(librarian_worker(X), T) :- !, f('~w adalah pekerja pustakawan (librarian worker)', [X], T).
teks(farmer_worker(X), T) :- !, f('~w adalah pekerja petani (farmer worker)', [X], T).
teks(tidak_petani(X), T) :- !, f('~w tidak berprofesi petani', [X], T).
teks(tidak_pustakawan(X), T) :- !, f('~w tidak berprofesi pustakawan', [X], T).
teks(experienced_trader(X), T) :- !, f('~w adalah trader berpengalaman', [X], T).
teks(multi_offer_trader(X), T) :- !, f('~w menawarkan sedikitnya dua trade yang berbeda', [X], T).
teks(menawarkan(V, O), T) :- !, f('~w menawarkan ~w', [V, O], T).
teks(ditawarkan_oleh(O, V), T) :- !, f('~w ditawarkan oleh ~w', [O, V], T).
teks(offered_by_andi(O), T) :- !, f('~w ditawarkan oleh villager_andi', [O], T).
teks(book_trader(X), T) :- !, f('~w adalah pedagang buku', [X], T).
teks(elite_book_trader(X), T) :- !, f('~w adalah trader buku elit', [X], T).
teks(suspended_trader(X), T) :- !, f('~w sedang ditangguhkan', [X], T).
teks(tidak_ditangguhkan(X), T) :- !, f('~w tidak sedang ditangguhkan', [X], T).
teks(licensed_trader(X), T) :- !, f('~w adalah trader berizin', [X], T).
teks(memiliki_izin(V, P), T) :- !, f('~w memiliki izin ~w', [V, P], T).
teks(izin_valid_tercatat(P), T) :- !, f('~w memakai izin valid yang tercatat di daftar izin', [P], T).
teks(transaction_rejected(P), T) :- !, f('transaksi ~w ditolak karena tidak ada izin valid yang tercatat', [P], T).
teks(authorized_transaction(P), T) :- !, f('transaksi ~w diizinkan', [P], T).
teks(daftar_izin_lengkap, T) :- !, f('daftar izin dianggap lengkap', [], T).
teks(dapat_membeli(P, Item, Q), T) :- !, f('~w mampu membeli ~w ~w', [P, Q, Item], T).
teks(can_purchase_books(P), T) :- !, f('~w dapat membeli buku sesuai kebutuhan', [P], T).
teks(bonus_eligible_player(P), T) :- !, f('~w berhak atas bonus mingguan', [P], T).
teks(minggu_pemain(P, W), T) :- !, f('~w bertransaksi pada minggu ~w', [P, W], T).
teks(jumlah_transaksi_valid(P, W, N), T) :- !, f('~w punya ~w transaksi valid pada minggu ~w', [P, N, W], T).
teks(batas_level_berpengalaman(B), T) :- !, f('batas level berpengalaman adalah ~w', [B], T).
teks(batas_bonus_mingguan(B), T) :- !, f('batas bonus mingguan adalah ~w transaksi', [B], T).
teks(kuantitas_pembelian(I, Q), T) :- !, f('kebutuhan pembelian adalah ~w ~w', [Q, I], T).
teks(harga_satuan(I, H), T) :- !, f('harga satuan ~w adalah ~w emerald', [I, H], T).
teks(registri_izin(R), T) :- !, f('~w adalah daftar izin resmi', [R], T).
teks(G, T) :- f('~q', [G], T).
