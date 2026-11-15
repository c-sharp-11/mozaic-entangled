# 3E Entangled

**Polyphonic Performance Sequencer for Mozaic**

**Version 1.0**  
November 2026


## Introduction

**Entangled** is a **playable sequencer** that interacts with the performer by turning played notes into evolving musical streams. It creates polyphonic sequences and can trigger multiple instruments simultaneously.

At the heart of Entangled is a simple principle: **simple musical patterns interfere to create more complex patterns.**

Designed for exploration and live performance, Entangled generates animated melody lines and counterpoint-like textures, dense harmonic structures and rhythmic patterns.


***
### Quick Start

- Load Mozaic into a host for AUv3 and import the preset 3E Entangled.mozaic.
- Route a MIDI controller into Entangled.
- Route the output of Entangled to an instrument.
- Hold a note or a chord and experiment with the knobs.


***
### How Entangled Works

Each played note generates a **Stream** of output notes. Each Stream originates from a **Seed**, a repeating melodic fragment that is transposed to the pitch of the played note.

The Seed is then transformed by **Motions**, **Rhythms** and **Forms**. 

**Motions** are melodic algorithms that stretch, compress, superimpose and otherwise transform the Seed.

A **Rhythm** defines a rhythmic pattern together with a set of articulations such as velocity, gate, ratchets and random variations.

**Forms** create evolving musical structures by transforming Motions, Rhythms and Articulation over a cycle of sections.

#### Polyphony

Each played note creates a separate **Stream**, synchronized in various ways with the other Streams and with the host tempo. A maximum of 15 Streams can coexist.

Streams are processed in two **Registers**, **I** and **II**. Each Register has its own independent parameter set, allowing each Registers to take on a distinct musical role. Imagine them as two sequencers in one.

By default Streams are assigned to Registers using a split note. 
The **Split** knob on the Options page provides several alternative methods for assigning played notes to Registers.

#### Timing

When you play a note while there is no other note playing, the Stream starts immediately and establishes the time grid. Following notes are quantized to this grid. This creates a very free playing feel: you don't have to follow the clock — you create an initial pulse, to which the following notes are quantized.
When the host transport is running the grid is given by the host clock, so all notes are quantized to the host clock.
Running Streams catch up automatically when the host transport starts.

