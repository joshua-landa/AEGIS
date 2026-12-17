// Map viewpoints used by the demo's region selector and walkthrough.

export interface MapFocus {
  center: [number, number]
  zoom: number
}

export const REGIONS: { name: string, focus: MapFocus }[] = [
  { name: 'World', focus: { center: [-60, 25], zoom: 1.5 } },
  { name: 'Contiguous U.S.', focus: { center: [-97, 38.5], zoom: 3.4 } },
  { name: 'Alaska & Aleutians', focus: { center: [-165, 56], zoom: 3.2 } },
  { name: 'California', focus: { center: [-119.5, 37], zoom: 5 } },
  { name: 'Hawaii', focus: { center: [-157, 20.5], zoom: 5.6 } },
  { name: 'Caribbean', focus: { center: [-70, 18.5], zoom: 4.4 } },
  { name: 'Western Pacific', focus: { center: [138, 25], zoom: 2.6 } }
]
