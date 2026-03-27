fetch('/api/tree')
    .then(response => response.json())
    .then(data => {
        // create a network
        const container = document.getElementById('mynetwork');
        const options = {
            nodes: {
                shape: 'dot',
                size: 30,
                font: { size: 14, face: 'arial' },
                borderWidth: 2,
                shadow: true
            },
            edges: {
                arrows: { to: { enabled: true, scaleFactor: 0.5 } },
                smooth: { type: 'cubicBezier' },
                font: { size: 12, align: 'middle' }
            },
            physics: {
                stabilization: true,
                solver: 'repulsion'
            },
            interaction: {
                hover: true,
                tooltipDelay: 200
            }
        };

        // convert data to vis format
        const nodes = new vis.DataSet(data.nodes);
        const edges = new vis.DataSet(data.edges);
        const network = new vis.Network(container, { nodes, edges }, options);

        // optional: fit view to show all nodes
        network.fit();
    })
    .catch(error => console.error('Error loading tree data:', error));
