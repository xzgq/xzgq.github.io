#!/bin/bash

sudo ss -tup | grep 'firefox-bin' | awk '{print $6}'
