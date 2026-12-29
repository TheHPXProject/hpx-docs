
..
    Copyright (C) 2022-2026 Dimitra Karatza
    Copyright (C) 2022-2026 The STE||AR Group

    SPDX-License-Identifier: BSL-1.0
    Distributed under the Boost Software License, Version 1.0. (See accompanying
    file LICENSE_1_0.txt or copy at http://www.boost.org/LICENSE_1_0.txt)

.. _modules_discovery_hpx_supervision_discover_and_join_api:

-----------------------------------
hpx::supervision::discover_and_join
-----------------------------------

Defined in header hpx/supervision_dispatch.hpp.

See :ref:`public_api` for a list of names and headers that are part of the public
|hpx| API.


See also:

   - :ref:`hpx::supervision::discovery_policy <modules_discovery_hpx_supervision_discovery_policy_api>`
   - :ref:`hpx::supervision::discover_peers <modules_discovery_hpx_supervision_discover_peers_api>`
   - :ref:`hpx::supervision::fan_out_join <modules_discovery_hpx_supervision_fan_out_join_api>`

.. doxygenfunction:: hpx::supervision::discover_and_join(registry const & local_registry, discovery_policy const & policy, chrono::steady_duration const & timeout)
   :project: hpx
.. doxygenfunction:: hpx::supervision::discover_and_join(registry const & local_registry, chrono::steady_duration const & timeout)
   :project: hpx
