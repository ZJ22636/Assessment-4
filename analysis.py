# Physics code
# slightly edited HZZAnalysis.ipynb code
# edits so cuts done in one function
# and returns 1 histogram rather than all weights
# histogram set to exact bins so returns say 68 numbers
# rather than all event masses


import numpy as np

import uproot
import awkward as ak
import vector


GeV = 1.0
lumi = 36.6

#Histogram bins
Xmin, Xmax, Step = 80 * GeV, 250 * GeV, 2.5 * GeV
Bin_Edges = np.arange(Xmin, Xmax + Step, Step)
Bin_centres = Bin_Edges[:-1] + Step / 2
Nbins = len(Bin_Edges) - 1

defs = {
    r'Data':{'dids':['data']},
    r'Background $Z,t\bar{t},t\bar{t}+V,VVV$':{'dids': [410470,410155,410218,
                                                        410219,412043,364243,
                                                        364242,364246,364248,
                                                        700320,700321,700322,
                                                        700323,700324,700325], 'color': "#6b59d3" }, # purple
    r'Background $ZZ^{*}$':     {'dids': [700600],'color': "#ff0000" },# red
    r'Signal ($m_H$ = 125 GeV)':  {'dids': [345060, 346228, 346310, 346311, 346312,
                                          346340, 346341, 346342],'color': "#00cdff" },# light blue
}

# Define what variables are important to our analysis
variables = ['lep_pt','lep_eta','lep_phi','lep_e','lep_charge','lep_type','trigE','trigM','lep_isTrigMatched',
            'lep_isLooseID','lep_isMediumID','lep_isLooseIso','lep_type']

weight_variables = ["filteff","kfac","xsec","mcWeight","ScaleFactor_PILEUP", "ScaleFactor_ELE", "ScaleFactor_MUON", "ScaleFactor_LepTRIGGER"]

#Cut Functions
# Cut lepton type (electron type is 11,  muon type is 13)
def cut_lep_type(lep_type):
    sum_lep_type = lep_type[:, 0] + lep_type[:, 1] + lep_type[:, 2] + lep_type[:, 3]
    lep_type_cut_bool = (sum_lep_type != 44) & (sum_lep_type != 48) & (sum_lep_type != 52)
    return lep_type_cut_bool # True means we should remove this entry (lepton type does not match)

# Cut lepton charge
def cut_lep_charge(lep_charge):
    # first lepton in each event is [:, 0], 2nd lepton is [:, 1] etc
    sum_lep_charge = lep_charge[:, 0] + lep_charge[:, 1] + lep_charge[:, 2] + lep_charge[:, 3] != 0
    return sum_lep_charge # True means we should remove this entry (sum of lepton charges is not equal to 0)

# Calculate invariant mass of the 4-lepton state
# [:, i] selects the i-th lepton in each event
def calc_mass(lep_pt, lep_eta, lep_phi, lep_e):
    p4 = vector.zip({"pt": lep_pt, "eta": lep_eta, "phi": lep_phi, "E": lep_e})
    invariant_mass = (p4[:, 0] + p4[:, 1] + p4[:, 2] + p4[:, 3]).M # .M calculates the invariant mass
    return invariant_mass


def cut_trig_match(lep_trigmatch):
    trigmatch = lep_trigmatch
    cut1 = ak.sum(trigmatch, axis=1) >= 1
    return cut1

def cut_trig(trigE,trigM):
    return trigE | trigM

def ID_iso_cut(IDel,IDmu,isoel,isomu,pid):
    thispid = pid
    return (ak.sum(((thispid == 13) & IDmu & isomu) | ((thispid == 11) & IDel & isoel), axis=1) == 4)

def calc_weight(weight_variables, events):
    total_weight = lumi * 1000 / events["sum_of_weights"]
    for variable in weight_variables:
        total_weight = total_weight * abs(events[variable])
    return total_weight

#Changed Applied cuts to just the one function
def apply_cuts(data):
    data = data[cut_trig(data.trigE, data.trigM)]
    data = data[cut_trig_match(data.lep_isTrigMatched)]
    data = data[data['lep_pt'][:, 0] > 20]
    data = data[data['lep_pt'][:, 1] > 15]
    data = data[data['lep_pt'][:, 2] > 10]
    data = data[ID_iso_cut(data.lep_isLooseID, data.lep_isMediumID,
                           data.lep_isLooseIso, data.lep_isLooseIso,
                           data.lep_type)]
    data = data[~cut_lep_type(data['lep_type'])]
    data = data[~cut_lep_charge(data['lep_charge'])]
    return data

def fill_histogram(mass, weights=None):
    mass = np.asarray(mass, dtype=float)
    if weights is None:
        counts, _ = np.histogram(mass, bins=Bin_Edges)
        return counts.astype(float), counts.astype(float)
    weights = np.asarray(weights, dtype=float)
    counts, _ = np.histogram(mass, bins=Bin_Edges, weights=weights)
    sum_weights_sqrd, _ = np.histogram(mass, bins=Bin_Edges, weights=weights**2)
    return counts, sum_weights_sqrd

#Process one root file and return result
def process_file(url, sample, fraction=1.0):
    is_data = (sample =='Data')
    counts = np.zeros(Nbins)
    sum_weights_sqrd = np.zeros(Nbins) #for err bars
    events_read = 0 #num events before cuts
    events_passed = 0   #num events after cuts
    
    tree = uproot.open(url + ":analysis")
    branches = variables + weight_variables + ["sum_of_weights"]
    for data in tree.iterate(branches, library="ak", entry_stop=int(tree.num_entries * fraction)):
        events_read +=len(data)
        data = apply_cuts(data)
        events_passed += len(data)
        mass = ak.to_numpy(calc_mass(data['lep_pt'], data['lep_eta'],
                                     data['lep_phi'], data['lep_e']))
        if is_data:
            #every event counts as 1
            batch_counts, batch_weights_sqrd = fill_histogram(mass)
        else: 
            #each event counts by its weight
            batch_counts, batch_weights_sqrd = fill_histogram(mass, ak.to_numpy(calc_weight(weight_variables, data)))
        counts += batch_counts
        sum_weights_sqrd += batch_weights_sqrd
        
    return {"sample": sample, "url": url, "counts": counts.tolist(),
            "sum_weights_sqrd": sum_weights_sqrd.tolist(),
            "events_read": events_read, "events_passed": events_passed}


            
    
    