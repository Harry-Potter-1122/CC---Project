# SLR1 Parser Project

This is a Python project for Compiler Construction course, implementing an SLR1 parser with GUI visualization.

## Features

- Grammar display
- DFA visualization
- Parsing table
- Step-by-step parsing simulation

## Grammar

E → E + T
E → T
T → T * F
T → F
F → ( E )
F → id

## Requirements

Install dependencies:

pip install -r requirements.txt

## Run

python main.py