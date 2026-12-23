from tools.four_color import write_plate


def write_project(output, settings, core, lid, panel):
    objects = [('Shell', 69, 200, [core]), ('Lid', 146, 208, [lid])]
    objects.extend((f'Panel {i}', x, 10, panel) for i,x in enumerate((55,128,201),1))
    labels = ('Graphite', 'Scarlet diffuser', 'Gold trim', 'White insignia')
    write_plate(output, settings, 'scarlet-mandelbrick.3mf', 'Mandelbrick', objects, labels)
