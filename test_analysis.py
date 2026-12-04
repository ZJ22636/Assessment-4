import awkward as ak
import numpy as np

from analysis import Bin_Edges, Nbins, cut_lep_charge, cut_lep_type, fill_histogram

#test hist bins same as notebooks
def test_binning_matches_notebook():
    assert Nbins == 68
    assert Bin_Edges[0] == 80 and Bin_Edges[-1] == 250

#only keep if charges add to 0
def test_charge_cut():
    charges = ak.Array([[1, -1, 1, -1], [1, 1, 1, -1]])
    # False = keep (sums to 0), True = remove
    assert cut_lep_charge(charges).tolist() == [False, True]

#only keep if lepton type correct combo
def test_type_cut():
    types = ak.Array([[11, 11, 13, 13], [11, 13, 13, 13]])  # 2e2mu kept, 1e3mu removed
    assert cut_lep_type(types).tolist() == [False, True]

#test adding histograms back together is all fine
def test_split_histograms_add_up_to_whole():
    # splitting work across 4 workers and adding histograms gives the same answer
    rng = np.random.default_rng(1)
    mass = rng.uniform(70, 260, 10_000)
    weights = rng.uniform(0.1, 2.0, 10_000)
    whole, whole_w2 = fill_histogram(mass, weights)
    parts = [fill_histogram(mass[i::4], weights[i::4]) for i in range(4)]
    assert np.allclose(sum(p[0] for p in parts), whole)
    assert np.allclose(sum(p[1] for p in parts), whole_w2)